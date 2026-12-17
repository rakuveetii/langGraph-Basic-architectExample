from typing import TypedDict
from langgraph.graph import StateGraph, END


BUDGET = 5_000_000      # the ceiling we want to stay under
MAX_ATTEMPTS = 3



class Car(TypedDict):
    name: str
    color: str
    cost: int
    combine: str
    carType: str
    attempts: int       # how many times we tried
    budget_check: str   # "ok" | "too_expensive"



def nameOfCar(state):
    return {"name": "audi"}

def colorOfCar(state):
    return {"color": "red"}

def costOfCar(state):
    # First time: expensive. Each retry: half the previous cost.
    attempts = state.get("attempts", 0)
    if attempts == 0:
        cost = 20_000_000
    else:
        cost = state["cost"] // 2
    print(f"[costOfCar] attempt {attempts + 1} | cost = {cost}")
    return {"cost": cost, "attempts": attempts + 1}



def checkBudget(state):
    verdict = "ok" if state["cost"] <= BUDGET else "too_expensive"
    print(f"[checkBudget] cost={state['cost']} vs budget={BUDGET} -> {verdict}")
    return {"budget_check": verdict}



def giveUp(state):
    return {"combine": f"Couldn't fit {state['name']} within budget {BUDGET}."}



def combine(state):
    output = (f"I have an {state['name']} car, colour is {state['color']}, "
              f"cost is {state['cost']}.")
    return {"combine": output}

def typeOfCar(state):
    if state["cost"] <= BUDGET:
        return {"carType": "premium"}
    return {"carType": "pro"}


# ------- NEW: the router function -------
def route_after_budget_check(state) -> str:
    if state["budget_check"] == "ok":
        return "affordable"
    if state["attempts"] >= MAX_ATTEMPTS:
        return "give_up"
    return "too_expensive"



builder = StateGraph(Car)

builder.add_node("carName",     nameOfCar)
builder.add_node("carColor",    colorOfCar)
builder.add_node("carCost",     costOfCar)
builder.add_node("checkBudget", checkBudget)      # NEW
builder.add_node("combine",     combine)
builder.add_node("carType",     typeOfCar)
builder.add_node("giveUp",      giveUp)           # NEW

builder.set_entry_point("carName")
builder.add_edge("carName",  "carColor")
builder.add_edge("carColor", "carCost")
builder.add_edge("carCost",  "checkBudget")        # changed: cost -> check first

# THE CONDITIONAL EDGE — this is the new part
builder.add_conditional_edges(
    "checkBudget",
    route_after_budget_check,
    {
        "affordable":     "combine",   # good -> continue
        "too_expensive":  "carCost",   # bad  -> LOOP back and try again
        "give_up":        "giveUp",    # too many tries -> fallback
    },
)

builder.add_edge("combine",  "carType")
builder.add_edge("carType",  END)
builder.add_edge("giveUp",   END)

graph = builder.compile()
finalResult = graph.invoke({})

print("\n--- FINAL ---")
print(finalResult)
print(finalResult.get("combine"))