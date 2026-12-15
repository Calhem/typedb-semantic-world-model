"""Group every WorldModel callable (MRO) by responsibility; print counts and source lines per group.
Run: uv run --offline python -I audit/ea/methods.py <WT>/src"""
import sys, inspect, collections
sys.path.insert(0, sys.argv[1])
import worldmodel as w
G = {
 "A connection/transactions/caches": "_reset_caches _reading create open operation _batch _writing _now _mint",
 "B writes (assertions, entities, worlds)": "add_entity create_world _ensure_proposition describe_event attest deny accept end record_event move declare_existence create_thing destroy depend position relate_frames anchor_frame grant claim_effect claim_cause describes_link measure define_unit define_quality_kind define_capability _set_attributes declare_slot _declare_core_slots",
 "C schema vocabulary/type lattice": "event_role_constraints _event_constraints _schema_lattice ancestors is_a is_a_any core_type core_role role_names check_roles mandatory_roles check_complete slots _constraints _param_names proposition_types modules",
 "D loading/queries (read, filter, join)": "_kinds_of _kind_of_id _players proposition_id proposition content count world_kind _attestation _world_chain _filters _level _supersessions _anchored _load _absent visible _role_maps _view _contents _slot_rivals _scope_rivals _attested_scopes _proposition_by_id account_attestations _links _description_links _holdings _unit _dimension_of names find evidence_of _with_visible_records _facts",
 "E judgement (acceptance, conflict, constraints)": "_class _judge _conflicts _alternatives _constraint_support _answer _question value_at value_of _value holds judgement facts_about _records _judge_constraints _attested_conflicts _judgement _record _content_key",
 "F identity": "identity _identity_links _linked_ids _selective_identity",
 "G temporal/dynamics (events, accounts, causes)": "interval _admissible_accounts temporal_accounts account describe_occurrence effects_of _outcome_transitions changes _key_of _established_occurrences _occurrence_entries _links_considered _status_at _applicability _events_claiming occurrences_of before occurrence_status _event_roles _resolved_role causes_of explain process_steps actions_of history events certainly_before descriptions occurrence exists",
 "H structural/spatial traversal": "parts dependencies direct_dependencies _closure poses frame_info composition contents materials _frame_edges _search _blocks _relevant_edges _describe _resolve transform_between where",
 "I quantities and agency readers": "si_unit convert measurements _measurement_entries _in_si compare_measurements _incomparable _valid_overlap capable is_agent roles_of check_action agency_report",
 "J compatibility/migration/profiles": "compatibility _check_compatibility install_module has_proposition_ids upgrade_to_a0 has_instants upgrade_to_instant upgrade_to_event_roles upgrade_to_event_multiplicity profiles profile_status install_profile _schema_differences upgrade_profile upgrades_available",
 "K tooling/inspection (native comparison)": "parts_in_database frames_linked_in_database",
}
where = {m: g for g, ms in G.items() for m in ms.split()}
rows = collections.defaultdict(list)
seen = set()
for m in dir(w.WorldModel):
    if m.startswith("__"): continue
    v = getattr(w.WorldModel, m)
    if not callable(v): continue
    f = inspect.unwrap(v)
    src, ln = inspect.getsourcelines(f)
    fn = inspect.getsourcefile(f).split("/")[-1]
    rows[where.get(m, "UNCLASSIFIED")].append((m, fn, ln, len(src)))
    seen.add(m)
missing = set(where) - seen
print("not found:", sorted(missing))
tot = 0
for g in sorted(rows):
    r = rows[g]; n = sum(x[3] for x in r); tot += len(r)
    print(f"\n{g}: {len(r)} methods, {n} lines")
    print("  " + ", ".join(f"{m} ({fn}:{ln}, {k})" for m, fn, ln, k in sorted(r, key=lambda x: (x[1], x[2]))))
print("\ntotal", tot)
