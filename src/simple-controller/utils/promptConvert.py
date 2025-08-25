import orjson
import tiktoken
from collections import defaultdict


encoding = tiktoken.encoding_for_model("gpt-4o")

def json_to_prompt(data: dict):
    # print(data.keys())
    output = ""
    output += "Distance(The distance between two points):"
    for distance in data['distance']:
        # road = eval(distance)
        output += f"\n{distance[0]} {distance[1]} {data['distance'][distance]}"
    tags = defaultdict(list)
    # output += "Tags(Which machine can deal with this tag):"
    # for tag in data['tags']:
    #     output += f"\n{tag}:"
    #     for machine in data['tags'][tag]:
    #         output += f" {machine}"
    for machine in data['machines']:
        for tag in machine['tags']:
            tags[tag].append(machine['id'])
    output += "\nMachines(The information about machine):"
    for machine in data['machines']:
        used = len(machine['on_work']) + len(machine['on_wait']) + len(machine['on_road'])
        output += f"\n{machine["id"]}:"
        output += f" id {machine['id']} max {machine['max']} free {machine['max'] - used}"
        output += "\n\tSteps:"
        for tag in machine['tags']:
            output += f" {tag}"
        # output += "\n\troad:"
        # for road in machine['on_road']:
        #     output += f" {road}"
        # output += "\n\twork:"
        # for work in machine['on_work']:
        #     output += f" {work}"
        output += "\n\twait:"
        for wait in machine['on_wait']:
            output += f" {wait}"
    ban_carriers = []
    output += "\nShelves(The information about shelf):"
    for shelf in data['shelves']:
        output += f"\n{shelf["id"]}:"
        output += f" id {shelf['id']} max {shelf['max']}"
        # output += "\n\troad:"
        # for road_id in range(len(shelf["on_road"])):
        #     if road_id > 5: break
        #     output += f" {shelf['on_road'][road_id]}"
        output += "\n\twait:"
        for wait_id in range(len(shelf["on_wait"])):
            if wait_id > 5 and shelf["id"] == "Input":
                ban_carriers.append(shelf['on_wait'][wait_id])
            else:
                output += f" {shelf['on_wait'][wait_id]}"
        if shelf["id"] == "Output":
            ban_carriers += shelf["on_wait"]
    # print(ban_carriers)
    output += "\nCarriers(The information about carrier):"
    for carrier in data['carriers']:
        if carrier["id"] in ban_carriers: 
            continue
        output += f"\n{carrier["id"]}: id {carrier['id']} status "
        if carrier['status'] == 0:
            output += "WORK"
        if carrier['status'] == 1:
            output += "WAIT"
        if carrier['status'] == -1:
            output += "FINISH"
        output += f" at {carrier['at']}"
        if carrier["current"] != len(carrier["workflow"]):
            output += f" cur_workflow {carrier["workflow"][carrier['current']][0]}"
        else:
            output += " cur_workflow Output"
    #     for key in carrier:
    # # 输出搬运车信息
    #         if key == "workflow": continue
    #         output += f" {key} {carrier[key]}"
        output += f"\n\tworkflow:"
        for workflow in carrier['workflow']:
            output += f" {workflow[0]} {workflow[1]}"
    output += "\nSteps(Which machine can deal with this steps):\n"
    for tag in tags.keys():
        output += "\t" + tag + ": " + " ".join(tags[tag]) + "\n"
    # 输出两点之间的距离
    # print("input", len(encoding.encode(output)))
    return output