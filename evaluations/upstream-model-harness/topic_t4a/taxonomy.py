"""Prototype texts: taxonomy names and short descriptions only, written from config/development_types.yaml, the EventType
comments in osint_monitor/core/models.py and SPEC section 6 (out_of_scope). Authored without reading any gold case;
no keyword lists, no gold-derived text. ``other`` and ``unknown`` have no prototype: they are never emitted (abstain)."""

DESCRIPTIONS = {
    "bilateral_meeting": "bilateral meeting: two leaders or officials meet or hold direct talks with each other",
    "multilateral_meeting": "multilateral meeting: ministers or officials of several countries meet at a conference, council or forum",
    "summit": "summit: heads of state or government meet at a summit",
    "negotiation": "negotiation: parties hold, resume or break off negotiations or peace talks",
    "diplomatic_visit": "diplomatic visit: an official or diplomat visits a foreign country",
    "agreement": "agreement: parties sign or reach an agreement or a deal",
    "treaty": "treaty: a treaty or convention is signed, ratified or withdrawn from",
    "sanctions": "sanctions: a government imposes, extends or lifts sanctions, tariffs or an embargo on a country, company or person",
    "military_action": "military action: armed forces carry out airstrikes, missile attacks, shelling, an offensive or an invasion",
    "deployment": "deployment: troops, warships, aircraft or weapon systems are deployed or moved to a region",
    "military_exercise": "military exercise: armed forces hold drills, war games or training exercises",
    "ceasefire": "ceasefire: a truce or cessation of hostilities is agreed, announced or violated",
    "arms_transfer": "arms transfer: weapons or military aid are sold, delivered or approved for another country",
    "security_incident": "security incident: a terrorist attack, shooting, bombing, cyberattack, arrest or hostage taking",
    "election": "election: a vote, ballot, election campaign, election result or referendum",
    "appointment": "appointment: someone is appointed, nominated or named to an official post",
    "resignation": "resignation: an official resigns, steps down, or is dismissed or removed from office",
    "policy_change": "policy change: a government announces a new law, policy, regulation, reform or decree",
    "economic_action": "economic action: a government or central bank takes an economic decision on rates, budget, trade, subsidies or energy",
    "significant_statement": "significant statement: an official or leader makes an important public statement or declaration",
    "threat": "threat: someone threatens military force, retaliation or punitive measures",
    "warning": "warning: an official warns of danger, risk, consequences or an impending crisis",
    "commentary": "commentary: opinion or analysis about events and politics",
    "out_of_scope": "out of scope: not geopolitical, such as a sports match, entertainment, culture, stock market, company earnings, "
                    "ordinary crime, health, obituary, accident or weather",
}
TYPES = list(DESCRIPTIONS)
