import argparse
from faker import Faker
import orjson as json
from icecream import ic
from queue import PriorityQueue


from utils.functions import parse_int_range, generate_data
from utils.greedy import RandomGreddy
from utils.statusManager import StatusManager
from utils.promptConvert import json_to_prompt
from models import Machine, Carrier, Shelf
import random
from scheduler.LLMscheduler import QwenLoraPredictor
from utils.thoughtBuilder import ThoughtBuilder
import requests


def init_remote_server(url: str, tags: dict[str, list[str]]):
    response = requests.post(f"{url}/init", json=tags, timeout=5)
    if response.json() != { "statue": "ok" }:
        raise Exception("Failed to init remote server")

def query_remote_server(url: str, data: dict):
    req = {}
    req["distance"] = { f"(\"{k[0]}\", \"{k[1]}\")": v for k, v in data["distance"].items() }
    req["machines"] = { mac["id"]: mac for mac in data["machines"] }
    req["shelves"] = { shelve["id"]: shelve for shelve in data["shelves"] }
    req["carriers"] = { carrier["id"]: carrier for carrier in data["carriers"] }
    response = requests.post(f"{url}/schedule", json=req, timeout=(5, 60))
    response_info = {
        "状态码": response.status_code,
        "原因短语": response.reason,
        "响应头": dict(response.headers),
        "响应内容(文本)": response.text,
        "响应内容(JSON)": None,
        "响应内容(原始字节)": response.content[:100] + b"..." if len(response.content) > 100 else response.content,
        "编码": response.encoding,
        "URL": response.url,
        "历史重定向": [resp.url for resp in response.history] if response.history else None,
        "Cookies": dict(response.cookies),
        "耗时": response.elapsed.total_seconds(),
    }
    # print(response_info)
    # input()
    return response.json()

def query_metrics_remote_server(url: str):
    response = requests.get(f"{url}/metrics", timeout=5)
    return response.json()

fake = Faker()
thought_builder = ThoughtBuilder()
parse = argparse.ArgumentParser(description='Simple controller')
parse.add_argument('--data', type=str, default='', help="data folder path")
parse.add_argument('--machine', type=int, default=10, help="num of machines")
parse.add_argument('--shelf', type=int, default=5, help="num of shelves")
parse.add_argument('--carrier', type=int, default=50, help="num of carriers")
parse.add_argument('--tag', type=int, default=5, help="num of tags of machine or shelve, replace workflow at least three")
# parse.add_argument('--robot', '-r', type=int, help="num of robots")
parse.add_argument('--distance', type=parse_int_range, default=(1, 10), help="distance between machines")
parse.add_argument('--save', type=str, default='', help="save random data path")
parse.add_argument('--seed', type=int, default=42, help="random seed")
parse.add_argument('--debug', action='store_true', help="debug mode")
parse.add_argument('--logs', type=str, default='', help="logs path")
parse.add_argument('--use-model', action='store_true', help="use model to generate data")
parse.add_argument('--use-remote-server', type=str, default=None, help="use remote server to generate schedule")
parse.add_argument('--model-path', type=str, default='gpt-3.5-turbo', help="model name")
if __name__ == '__main__':
    args = parse.parse_args()
    Faker.seed(args.seed)
    if args.debug:
        ic.enable()
    else:
        ic.disable()
    if args.seed == -1:
        random.seed()
    else:
        random.seed(args.seed)
    tags: dict[str, list[str]] = {}
    machines: dict[str, Machine] = {}
    shelves: dict[str, Shelf] = {}
    carriers: dict[str, Carrier] = {}
    distance: dict[tuple[str, str], int] = {}
    output_path = './data/tmp.json'
    if args.use_model:
        if "Qwen" in args.model_path:
            predictor = QwenLoraPredictor(args.model_path, args.adapter_path, tags)
        else:
            # predictor = QwenLoraPredictor()
            print("Model not found, using default model")
            raise
    if args.data == '':
        tags, machines, shelves, carriers, distance = generate_data(args.tag, args.machine, args.shelf, args.carrier, args.distance)
        if args.save != '':
            with open(args.save, 'wb') as f:
                f.write(json.dumps({
                    'tags': tags,
                    'machines': { k: v.model_dump() for k, v in machines.items() },
                    'shelves': { k: v.model_dump() for k, v in shelves.items() },
                    'carriers': { k: v.model_dump() for k, v in carriers.items() },
                    'distance': { f"(\"{k[0]}\", \"{k[1]}\")": v for k, v in distance.items() }
                }, option=json.OPT_INDENT_2))
    else:
        data = json.loads(open(args.data, 'rb').read())
        tags = data['tags']
        machines = { k: Machine(**v) for k, v in data['machines'].items() }
        shelves = { k: Shelf(**v) for k, v in data['shelves'].items() }
        carriers = { k: Carrier(**v) for k, v in data['carriers'].items() }
        distance = { eval(k): v for k, v in data['distance'].items() }
    if args.logs != '':
        output_path = args.logs
        f_output = open(output_path, 'wb')
    elif args.data != '':
        output_path = args.data.replace('.json', '.out.json')
    elif args.save != '':
        output_path = args.save.replace('.json', '.out.json')
    work_queue: PriorityQueue[tuple[int, tuple[str, str, str]]] = PriorityQueue()
    # 两种任务：
    # move   carrier_id machine_id: 将 carrier_id 放到 machine_id
    #     如果机台为空，则开始处理这个载具，并添加finish任务
    #     如果机台非空，则直接放到机台
    # finish carrier_id machine_id: machine_id 加工完了 carrier_id
    #     如果机台还有其他载具，则添加finish任务
    scheduler = RandomGreddy(tags)
    manager = StatusManager(machines, shelves, carriers, distance)
    result = []
    if args.use_remote_server:
        init_remote_server(args.use_remote_server, tags)
    while not manager.finished():
        if args.debug:
            input()
        if manager.time_to_update():
            manager.updateStatus()
        statue = {
            "machines": [machine.model_dump() for machine in machines.values()],
            "shelves": [shelf.model_dump() for shelf in shelves.values()],
            "carriers": [carrier.model_dump(mode="json") for carrier in carriers.values()],
            "distance": distance
        }
        # print(statue["shelves"])
        # input()
        if args.use_model:
            rep = predictor.predict(
                instruction="根据当前工厂生产情况规划下一步行动",input_text=json_to_prompt(statue),
                log=True
            )
            try:
                output = json.loads(rep)
                carrier, orgi, dest = output['carrier'], output['orgi'], output['dest']
            except Exception as e:
                ic(rep)
                print(e)
                print("Error in parsing output")
                carrier, orgi, dest = scheduler(manager.machines, manager.shelves, manager.carriers)
        elif args.use_remote_server:
            res = query_remote_server(args.use_remote_server, statue)
            carrier, orgi, dest = res['carrier'], res['orgi'], res['dest']
        else:
            carrier, orgi, dest = scheduler(manager.machines, manager.shelves, manager.carriers)
        ic(carrier, orgi, dest)
        thought = thought_builder.build_thought(manager, {
            "carrier": carrier,
            "orgi": orgi,
            "dest": dest
        })
        # print(thought)
        result.append({
            "instruction": "根据当前工厂生产情况规划下一步行动",
            # "input": json.dumps(statue).decode("utf-8"),
            "input": json_to_prompt(statue),
            "thought": thought,
            "output": json.dumps({
                "carrier": carrier,
                "orgi": orgi,
                "dest": dest
            }).decode("utf-8")
        })
        if args.logs:
            f_output.write(json.dumps(result[-1]))
            f_output.write(b'\n')
        if carrier is None:
            manager.updateStatus()
        else:
            manager.add_order(carrier, orgi, dest)
            manager.cost += 1
            
        ic(machines)
        ic(shelves)
    # if output_path:
    #     with open(output_path, 'wb') as f:
    #         for row in result:
    #             f.write(json.dumps(row))
    #             f.write(b'\n')
    ic(f"Total time: {manager.cost}")
    if args.use_remote_server:
        print(query_metrics_remote_server(args.use_remote_server))