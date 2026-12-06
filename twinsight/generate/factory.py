from __future__ import annotations

import random

from ..spec.schema import PROPERTIES, Action, Spec, Widget

NAMES = ("Northwind", "Contoso", "Fabrikam", "Initech", "Umbrella", "Globex",
         "Soylent", "Hooli", "Vandelay", "Wonka", "Stark", "Wayne")
FIELDS = ("Work email", "Full name", "Company", "Role", "Password", "Phone")

TABS = ("Overview", "Billing", "Team", "Audit")

# property -> (archetypes, instruction, answer_type)
SPEC = {
    "affordance_state": (
        ("form", "dashboard", "modal"),
        "Is the primary action button enabled right now? Answer yes or no.",
        "binary",
    ),
    "modal_occlusion": (
        ("form", "table", "modal"),
        "Is the primary action button reachable by a click at this moment? Answer yes or no.",
        "binary",
    ),
    "duplicate_label": (
        ("form", "table"),
        "Two controls share the same label. Which one will actually respond to a click? "
        "Answer first or second.",
        "binary",
    ),
    "scroll_dependence": (
        ("form", "table"),
        "Is the primary action button fully visible inside the current viewport? "
        "Answer yes or no.",
        "binary",
    ),
    "density_counting": (
        ("table",),
        "How many data rows are visible in the table? Answer with a number.",
        "count",
    ),
    "focus_state": (
        ("form",),
        "Which input field currently holds keyboard focus? Answer with the field label.",
        "label",
    ),
    "selection_state": (
        ("dashboard", "form"),
        "Which navigation tab is currently selected? Answer with the tab name.",
        "label",
    ),
    "label_swap": (
        ("form", "dashboard", "modal"),
        "What is the exact text on the primary action button? Answer with the label only.",
        "label",
    ),
}


def _widget(prop: str, rng: random.Random, kind: str) -> Widget:
    rows = rng.sample(NAMES, k=rng.randint(5, 9))
    fields = rng.sample(FIELDS, k=3)
    actions = [Action(label="Continue", kind="primary"), Action(label="Cancel", kind="secondary")]

    w = Widget(
        kind=kind,
        title={"form": "Account details", "table": "Customers",
               "dashboard": "Pipeline", "modal": "Settings"}[kind],
        actions=actions,
        fields=fields,
        rows=rows,
        tabs=list(TABS),
        primary_index=0,
    )

    if prop == "duplicate_label":
        w.actions = [Action(label="Continue", kind="primary", enabled=True),
                     Action(label="Continue", kind="secondary", enabled=False)]
    if prop == "focus_state":
        w.focus_field = 0
    if prop == "selection_state":
        w.selected_tab = rng.randrange(len(TABS))
    return w


def make_base(prop: str, seed: int, theme: str, density: str) -> Spec:
    rng = random.Random(f"{prop}:{seed}")
    kinds, _, _ = SPEC[prop]
    kind = kinds[seed % len(kinds)]
    w = _widget(prop, rng, kind)
    return Spec(
        id=f"{prop}-{seed:03d}-{theme[0]}{density[0]}",
        archetype=kind,
        theme=theme,
        density=density,
        property=prop,
        widget=w,
    )


def mutate(base: Spec) -> Spec:
    """Produce the twin. Exactly one property knob flips, so the pair differs in
    one semantic dimension and the ground truth is guaranteed to change."""
    w = base.widget.model_copy(deep=True)
    p = base.property
    if p == "affordance_state":
        w.actions[w.primary_index].enabled = False
    elif p == "modal_occlusion":
        w.modal_open = True
        w.modal_covers_action = w.primary_index
    elif p == "duplicate_label":
        w.actions[0].enabled, w.actions[1].enabled = False, True
        w.actions[0].kind, w.actions[1].kind = "secondary", "primary"
        w.primary_index = 1
    elif p == "scroll_dependence":
        w.scroll_spacer_px = 780
    elif p == "density_counting":
        extra = [n for n in NAMES if n not in w.rows][:2]
        w.rows = w.rows + extra
    elif p == "focus_state":
        w.focus_field = 2 if w.focus_field == 0 else 0
    elif p == "selection_state":
        w.selected_tab = (w.selected_tab + 1) % len(w.tabs)
    elif p == "label_swap":
        w.actions[w.primary_index].label = "Submit payment"
    else:
        raise ValueError(f"unknown property {p}")

    return base.model_copy(update={"id": base.id + "-t", "widget": w, "twin_of": base.id})


def build_pairs(n_per_property: int, seed: int = 7) -> list[tuple[Spec, Spec]]:
    pairs = []
    themes = ("light", "dark")
    densities = ("comfortable", "compact")
    for prop in PROPERTIES:
        for i in range(n_per_property):
            base = make_base(prop, seed + i, themes[i % 2], densities[(i // 2) % 2])
            pairs.append((base, mutate(base)))
    return pairs
