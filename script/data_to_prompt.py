import orjson
import ast
import tiktoken

with open("../data/5-5-100-5-000.json", "rb") as f:
    json_bytes = f.read()
    data = orjson.loads(json_bytes)

def convert_to_prompt(data: str):
    data = orjson.loads(data.encode("utf-8"))

    output = "Tags(Which machine can deal with this tag):"
    for tag in data['tags']:
        output += f"\n{tag}:"
        for machine in data['tags'][tag]:
            output += f" {machine}"

    output += "\nMachines(The information about machine):"
    for machine in data['machines']:
        output += f"\n{machine}:"
        output += f" id {data['machines'][machine]['id']} max {data['machines'][machine]['max']}"
        output += "\n\ttags:"
        for tag in data['machines'][machine]['tags']:
            output += f" {tag}"
        output += "\n\troad:"
        for road in data['machines'][machine]['on_road']:
            output += f" {road}"
        output += "\n\twork:"
        for work in data['machines'][machine]['on_work']:
            output += f" {work}"
        output += "\n\twait:"
        for wait in data['machines'][machine]['on_wait']:
            output += f" {wait}"

    output += "\nShelves(The information about shelf):"
    for shelf in data['shelves']:
        output += f"\n{shelf}:"
        output += f" id {data['shelves'][shelf]['id']} max {data['shelves'][shelf]['max']}"
        output += "\n\troad:"
        for road_id in range(len(data["shelves"][shelf]["on_road"])):
            if road_id > 5: break
            output += f" {data['shelves'][shelf]['on_road'][road_id]}"
        output += "\n\twait:"
        for wait_id in range(len(data["shelves"][shelf]["on_wait"])):
            if wait_id > 5: break
            output += f" {data['shelves'][shelf]['on_wait'][wait_id]}"

    output += "\nCarriers(The information about carrier):"
    for carrier in data['carriers']:
        output += f"\n{carrier}:"
        for key in data['carriers'][carrier]:
            if key == "workflow": continue
            output += f" {key} {data['carriers'][carrier][key]}"
        output += f"\n\tworkflow:"
        for workflow in data['carriers'][carrier]['workflow']:
            output += f" {workflow[0]} {workflow[1]}"

    # output += "\nDistance(The distance between two points):"
    # for distance in data['distance']:
    #     road = eval(distance)
    #     output += f"\n{road[0]} {road[1]} {data['distance'][distance]}"

    encoding = tiktoken.encoding_for_model("gpt-4")  # 或 gpt-3.5-turbo
    num_tokens = len(encoding.encode(output))
    print(f"Token 数量: {num_tokens}")
    
    return output