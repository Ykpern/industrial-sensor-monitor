"""Consecutive-breach alarm activation and clearance with event history."""

def analyze(data):
    limit=data["consecutive"]
    if limit<1: raise ValueError("Invalid activation count")
    channels={name:{"streak":0,"active":False,"events":[]} for name in data["limits"]}
    for index,sample in enumerate(data["samples"]):
        for name,threshold in data["limits"].items():
            state=channels[name]
            exceeds=sample[name]>threshold
            state["streak"]=state["streak"]+1 if exceeds else 0
            if state["streak"]>=limit and not state["active"]:
                state["active"]=True; state["events"].append({"index":index,"state":"active"})
            elif state["active"] and not exceeds:
                state["active"]=False; state["events"].append({"index":index,"state":"clear"})
    return {"channels":channels,"active":sorted(k for k,v in channels.items() if v["active"])}
