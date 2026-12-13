"""Small closed modality and reporting-verb lexicons per language (SPEC section 3). Lemmas as spaCy gives them.
Used only for intent and speaker detection, never for the action type."""

REPORTING = {
    "en": {"say", "tell", "warn", "claim", "state", "announce", "declare", "insist", "add", "argue", "assert", "admit",
           "confirm", "deny", "accuse", "allege", "stress", "note"},
    "es": {"decir", "afirmar", "advertir", "asegurar", "declarar", "señalar", "indicar", "negar", "acusar", "denunciar",
           "anunciar", "confirmar", "sostener", "añadir"},
    "it": {"dire", "affermare", "avvertire", "dichiarare", "sostenere", "accusare", "negare", "smentire", "annunciare",
           "denunciare", "confermare", "aggiungere", "precisare"},
}
# intent -> lemma sets. A lemma counts when it is the root of the headline clause, or a verb directly governed by it
# (xcomp / ccomp / conj / aux), so "plans to impose" and "vows to retaliate" are read from the main clause only.
INTENT_LEMMAS = {
    "denied": {"en": {"deny", "refute", "dismiss", "rebut"}, "es": {"negar", "desmentir", "rechazar"},
               "it": {"negare", "smentire", "respingere"}},
    "reported_allegation": {"en": {"accuse", "allege", "claim", "suspect"}, "es": {"acusar", "alegar", "sospechar", "denunciar"},
                            "it": {"accusare", "sospettare", "denunciare"}},
    "threatened": {"en": {"threaten", "vow", "pledge", "swear"}, "es": {"amenazar", "jurar", "prometer"},
                   "it": {"minacciare", "giurare", "promettere"}},
    "called_for": {"en": {"urge", "demand", "call", "press", "appeal", "ask", "implore"},
                   "es": {"pedir", "exigir", "instar", "reclamar", "solicitar", "llamar"},
                   "it": {"chiedere", "esortare", "invitare", "esigere", "sollecitare", "pretendere"}},
    "announced_planned": {"en": {"plan", "intend", "prepare", "schedule", "set", "propose", "aim", "seek", "consider"},
                          "es": {"planear", "proponer", "preparar", "prever", "programar", "pretender", "buscar"},
                          "it": {"pianificare", "proporre", "preparare", "prevedere", "programmare", "intendere", "puntare"}},
}
# surface (lower-case) modal / conditional markers anywhere in the clause
HYPOTHETICAL = {"en": {"could", "would", "might", "may", "if", "whether"},
                "es": {"podría", "podrían", "si", "quizá", "quizás", "tal vez"},
                "it": {"potrebbe", "potrebbero", "se", "forse", "sarebbe", "sarebbero"}}
FUTURE_AUX = {"en": {"will", "shall"}, "es": set(), "it": set()}
# intent mapping to action_type (T2): threatened -> threat, called_for -> significant_statement
T2_MAP = {"threatened": "threat", "called_for": "significant_statement"}
