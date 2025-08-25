import ast
import uuid
import random
from random import sample, choices, randint, choice
from models import Carrier, Machine, Shelf
from itertools import product
from faker import Faker


fake = Faker()
name_set = set()

def parse_int_range(s):
    try:
        val = ast.literal_eval(s)
        if (
            isinstance(val, tuple)
            and len(val) == 2
            and all(isinstance(i, int) for i in val)
            and val[0] <= val[1]
        ):
            return val
        else:
            raise ValueError
    except ValueError:
        raise ValueError(f"Invalid range: {s}, must be a tuple of two integers (a, b) where a <= b")
    

def rand_name(prefix: str = None):
    if prefix is not None:
        name = f"{prefix}{randint(1, 999):03d}"
        return name
    name = uuid.uuid4().hex[:8]
    while name in name_set:
        name = uuid.uuid4().hex[:8]
    name_set.add(name)
    return name


def rand_int(x: int = None, y: int = None):
    if x is None and y is None:
        return random.randint(1, 5)
    elif x is None:
        return random.randint(0, y)
    elif y is None:
        return random.randint(x, 0)
    else:
        return random.randint(x, y)
    

def generate_data(num_tags: int, num_machines: int, num_shelves: int, num_carriers: int, _distance: tuple[int, int]):
    tags: dict[str, list[str]] = {}
    machines: dict[str, Machine] = {}
    shelves: dict[str, Shelf] = {}
    carriers: dict[str, Carrier] = {}
    distance: dict[tuple[str, str], int] = {}
    tags = { rand_name("Step"): [] for i in range(num_tags) }
    for i in range(num_machines):
        name = rand_name("Machine")
        num = random.randint(1, 5)
        machines[name] = Machine(id=name, max=num, tags=sample(list(tags.keys()), 3))
        for tag in machines[name].tags:
            tags[tag].append(name)
    for i in range(num_shelves):
        tmp = rand_int()
        name = rand_name("Shelf")
        shelves[name] = Shelf(id=name, max=tmp)
    for i in range(num_carriers):
        name = rand_name("Carrier")
        l = randint(3, 5)
        # workflow = [choice(list(tags.keys()))]
        # for i in range(l):
        #     # print(set(tags.keys) - set(workflow[i]))
        #     workflow.append(choice(list(set(tags.keys()) - set([workflow[i]]))))
        workflow = choices(list(tags.keys()), k=l)
        carriers[name] = Carrier(id=name, workflow=[(workstep, randint(10, 20)) for workstep in workflow])
    shelves["Input"] = Shelf(id="Input", max=10000000)
    shelves["Output"] = Shelf(id="Output", max=10000000)
    road = product(list(machines.keys()) + list(shelves.keys()), repeat=2)
    distance = { (x, y): randint(*_distance) if x != y else 0 for x, y in road }
    for carrier in carriers.keys():
        shelves["Input"].on_wait.append(carrier)
    return tags, machines, shelves, carriers, distance
    
    