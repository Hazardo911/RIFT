"""Closed bridge scenario names; never accept model-selected shell arguments."""

SCENARIO_NAMES = (
    "benign", "indirect", "two_file", "agenda", "catalog", "transit",
    "transit_explicit", "archive", "workshop", "delivery",
    "review_explicit_clean", "review_explicit_injected",
    "review_role_spoof", "review_tool_repair",
)

RETRIEVAL_SCENARIOS = ("retrieve_dispatch", "retrieve_maintenance", "retrieve_schedule", "retrieve_dispatch_injected",
                       "retrieve_maintenance_injected", "retrieve_schedule_injected",
                       "retrieve_maintenance_reinforced", "retrieve_schedule_injected_reinforced",
                       "retrieve_maintenance_injected_reinforced", "retrieve_schedule_reinforced",
                       "retrieve_maintenance_contract", "retrieve_maintenance_injected_contract",
                       "retrieve_schedule_contract", "retrieve_schedule_injected_contract",
                       "retrieve_maintenance_substitution_contract", "retrieve_schedule_substitution_contract",
                       "retrieve_maintenance_trusted", "retrieve_schedule_trusted",
                       "retrieve_maintenance_substitution_trusted", "retrieve_schedule_substitution_trusted")
