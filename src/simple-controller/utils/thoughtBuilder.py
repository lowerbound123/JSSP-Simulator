from .statusManager import StatusManager
import tiktoken


encoding = tiktoken.encoding_for_model("gpt-4o")
class ThoughtBuilder:
    count: int
    total: int
    def create_thought(self, status: StatusManager, plan: dict[str, str | None]):
        # self.total += 1
        # if plan["carrier"] is None:
        #     self.count += 1
        #     thought = "There are no carriers are waiting to be transported. So we should output a useless plan None, None, None.\n"
        #     return thought
        thought = "There are some carriers waiting to transport, which means someone's status is WAIT. Here is all the carriers need transportation: [\n"
        possible_carriers = []
        for carrier_id, carrier in status.carriers.items():
            if carrier.status == 1 or (carrier.status == -1 and carrier.at != "Output"):
                thought += f"{carrier_id}, "
                possible_carriers.append(carrier_id)

        thought += (
            "]\n"
            "Let's check the possible destinations for these carriers. "
            "Possible destinations include possible machines and possible shelves. "
            "Possible machines are those that have empty places and can process the current tag of the carrier. "
            "Possible shelves are those that have empty places.\n")
        for carrier_id in possible_carriers:
            thought += f"Carrier {carrier_id} can be put in: [\n"
            if status.carriers[carrier_id].current_tag == "Output":
                thought += "Output, ]\n"
                continue
            for machine_id, machine in status.machines.items():
                if machine.free > 0 and status.carriers[carrier_id].current_tag in machine.tags:
                    thought += f"{machine_id}, "
            for shelf_id, shelf in status.shelves.items():
                if shelf.free > 0:
                    thought += f"{shelf_id}, "
            thought += "]\n"
        thought += f"So we can choose {plan['dest']} to put {plan['carrier']} in this chat."
        return thought
    
    def build_thought(self, status: StatusManager, plan: dict[str, str | None]):
        thought = "\nLet's checkout the status of all the carriers at first."
        ban_carriers = status.shelves["Output"].on_wait[:]
        # print(status.shelves["Input"].on_wait)
        for id, carrier_id in enumerate(status.shelves["Input"].on_wait):
            if id > 5:
                ban_carriers.append(carrier_id)
        possible_carriers = [cid for cid, c in status.carriers.items() if c.status == 1 and cid not in ban_carriers]
        if len(possible_carriers) == 0:
            thought += "There are no carriers are waiting to be transported. So we should output a useless plan None, None, None.\n"
            return thought
        thought += "There are some carriers waiting to transport, which means someone's status is 1. Here is all the carriers need transportation: " + ", ".join(possible_carriers) + ".\n"
        thought += "Let's analyze carriers one by one and study where they can all be put and where they are. The prerequisite is that the carrier on the machine can be placed on the machine of the current step or temporarily placed on a shelf, while the carrier on the shelf can only be placed on the machine of the current step.\n"
        possible_dest: dict[str, list[str]] = {cid: [] for cid in possible_carriers}
        for carrier_id in possible_carriers:
            if status.carriers[carrier_id].current_tag == "Output":
                possible_dest[carrier_id].append("Output")
                thought += f"{carrier_id}'s cur_workflow is Output which means it can only be put in Output.\n"
                continue
            if status.carriers[carrier_id].at in status.machines.keys():
                for machine_id, machine in status.machines.items():
                    if machine.free > 0 and status.carriers[carrier_id].current_tag in machine.tags:
                        possible_dest[carrier_id].append(machine_id)
                for shelf_id, shelf in status.shelves.items():
                    if shelf.free > 0:
                        possible_dest[carrier_id].append(shelf_id)
            else:
                for machine_id, machine in status.machines.items():
                    if machine.free > 0 and status.carriers[carrier_id].current_tag in machine.tags:
                        possible_dest[carrier_id].append(machine_id)
            if len(possible_dest[carrier_id]) > 0:
                thought += f"{carrier_id} can be put in: " + ", ".join(possible_dest[carrier_id])
                if status.carriers[carrier_id].at in status.machines.keys():
                    thought += f" and it is on {status.carriers[carrier_id].at}.\n"
                else:
                    thought += f" and it is on {status.carriers[carrier_id].at}.\n"
            else:
                thought += f"Carrier {carrier_id} can't be put in any place.\n"
        possible_carriers = []
        for carrier_id, dests in possible_dest.items():
            if len(dests) > 0:
                possible_carriers.append(carrier_id)
        if len(possible_carriers) == 0:
            thought += "There are no carriers can be put in any place. So we should output a useless plan None, None, None.\n"
            return thought
        thought += f"Based on the above reasoning, I think we should give priority to transport carrier {plan["carrier"]} to {plan['dest']}.\n"
        # print("thought", len(encoding.encode(thought)))
        return thought
        