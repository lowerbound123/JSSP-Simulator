from queue import PriorityQueue

from models import Carrier, CarrierStatus, Machine, Shelf
from icecream import ic


class StatusManager:
    def __init__(self, machines: dict[str, Machine], shelves: dict[str, Shelf], carriers: dict[str, Carrier], dist: dict[tuple[str, str], int]):
        self.machines = machines
        self.shelves = shelves
        self.carriers = carriers
        self.work_queue = PriorityQueue()
        self.cost = 0
        self.dist = dist
        
    def updateStatus(self):
        have_finished = False
        while True and not self.work_queue.empty():
            self.cost, ord = self.work_queue.get()
            ic(self.cost, ord)
            order, carrier_id, machine_id = ord
            # 将货物搬运到machine
            if order == 'move' and machine_id in self.machines.keys():
                if carrier_id not in self.machines[machine_id].on_road:
                    raise Exception("machine_id not in machines[machine_id].on_road but want to move to it")
                else:
                    self.carriers[carrier_id].at = machine_id
                    self.machines[machine_id].on_road.remove(carrier_id)
                    self.machines[machine_id].on_work.append(carrier_id)
                if self.machines[ord[2]].work == 1:
                    self.work_queue.put((self.cost + self.carriers[carrier_id].current_cost, ("finish", carrier_id, machine_id)))
            # 将货物搬运到shelf
            elif order == 'move' and machine_id in self.shelves.keys():
                if carrier_id not in self.shelves[machine_id].on_road:
                    raise Exception("machine_id not in shelves[machine_id].on_road but want to move to it")
                else:
                    self.carriers[carrier_id].at = machine_id
                    self.carriers[carrier_id].status = CarrierStatus.WAIT
                    self.shelves[machine_id].on_road.remove(carrier_id)
                    self.shelves[machine_id].on_wait.append(carrier_id)
            # 完成一个货物的生产
            elif order == 'finish' and machine_id in self.machines.keys():
                have_finished = True
                if carrier_id not in self.machines[machine_id].on_work:
                    raise Exception("machine_id not in machines[machine_id].on_work but want to finish it")
                else:
                    self.machines[machine_id].on_work.remove(carrier_id)
                    self.carriers[carrier_id].current += 1
                    if self.carriers[carrier_id].current_tag not in self.machines[machine_id].tags:
                        self.carriers[carrier_id].status = CarrierStatus.WAIT
                        self.machines[machine_id].on_wait.append(carrier_id)
                    else:
                        self.machines[machine_id].on_work.append(carrier_id)
                        self.carriers[carrier_id].status = CarrierStatus.WORK
                if self.machines[machine_id].work > 0:
                    carrier_id = self.machines[machine_id].on_work[0]
                    self.work_queue.put((self.cost + self.carriers[carrier_id].current_cost, ("finish", carrier_id, machine_id)))
            else:
                raise Exception("unknown order", order, carrier_id, machine_id)
            if not self.work_queue.empty():
                _cost, _ord = self.work_queue.get()
                self.work_queue.put((_cost, _ord))
                if _cost > self.cost and have_finished:
                # if _cost > self.cost:
                    break
    
    def add_order(self, carrier_id: str, orig: str, dest: str):
        if carrier_id not in self.carriers.keys():
            raise Exception("carrier_id not in carriers")
        # print((self.cost + self.dist[(orig, dest)], ("move", carrier_id, dest)))
        self.work_queue.put((self.cost + self.dist[(orig, dest)], ("move", carrier_id, dest)))
        self.carriers[carrier_id].status = CarrierStatus.WORK
        self.carriers[carrier_id].at = "road"
        if orig in self.machines.keys() and carrier_id in self.machines[orig].on_wait:
            self.machines[orig].on_wait.remove(carrier_id)
        elif orig in self.shelves.keys() and carrier_id in self.shelves[orig].on_wait:
            self.shelves[orig].on_wait.remove(carrier_id)
        else:
            raise Exception(f"{carrier_id} not in {orig} or {orig} not exist")
        if dest in self.machines.keys() and self.machines[dest].free >= 1:
            self.machines[dest].on_road.append(carrier_id)
        elif dest in self.shelves.keys() and self.shelves[dest].free >= 1:
            self.shelves[dest].on_road.append(carrier_id)
        else:
            raise Exception(f"{dest} not exist")
    
    def time_to_update(self):
        if self.work_queue.empty():
            return False
        else:
            _cost, _ord = self.work_queue.get()
            self.work_queue.put((_cost, _ord))
            if _cost < self.cost:
                ic(self.cost, _cost, _ord)
                raise Exception("cost not increasing")
            return _cost == self.cost
        
    def finished(self):
        return self.work_queue.empty() and len(self.carriers) == self.shelves["Output"].wait
    
    def json(self):
        return {
            "machines": [machine.model_dump() for machine in self.machines.values()],
            "shelves": [shelf.model_dump() for shelf in self.shelves.values()],
            "carriers": [carrier.model_dump() for carrier in self.carriers.values()],
            "distance": self.dist
        }