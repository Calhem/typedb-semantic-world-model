"""Split dict_owner.txt into (a) internal semantic state / write payloads, (b1) contract-bound reader responses,
(b2) other public responses (profiles, tooling). Classification by enclosing function, by hand (see lists)."""
import sys, collections
B1 = set("""dynamics._account_view dynamics._occurrence_entries dynamics._outcome_transitions dynamics._resolved_role
dynamics.causes_of dynamics.changes dynamics.describe dynamics.effects_of dynamics.explain dynamics.link_report
dynamics.occurrence_status dynamics.process_steps dynamics.state_at physical._describe physical._disputed
physical._resolve physical._search physical.frame_info physical.poses physical.transform_between physical.where
qualities._measurement_entries qualities.compare_measurements laboratory._calibration_over
laboratory._recorded_certificates laboratory.calibration_status laboratory.measurement_calibration
model._constraint_support model._value model.facts_about model.occurrence organisation.office_holders
semantics.evidence""".split())
B2 = set("""agency.agency_report agency.capable agency.check_action agency.roles_of organisation._official_at
organisation.official_act organisation.authorised organisation.offices_of laboratory.provenance
laboratory.interpretations mechanical.connections mechanical.replacement model.events model.history
model.direct_dependencies physical.contents physical.materials physical.tree judgement.claims compatibility.error
compatibility.<module> migration.migrate migration.representation_history profiles.install_profile
profiles.upgrade_profile profiles.upgrades_available profiles.schema_snapshot""".split())
WRITE = set("""model.accept model.add_entity model.attest model.create_world model.declare_slot model.end
organisation.act_in_office organisation.appoint organisation.authorise organisation.employment
laboratory.take_sample physical.relate_frames profiles._insert_event_role qualities.measure qualities.write_record""".split())
c = collections.Counter(); fns = collections.defaultdict(list)
for line in open(sys.argv[1]):
    p = line.split()
    if len(p) != 4: continue
    n, _, _, fn = p
    k = "b1 contract response" if fn in B1 else "b2 other public response" if fn in B2 else \
        "a2 internal write payload" if fn in WRITE else "a1 internal semantic state"
    c[k] += int(n); fns[k].append(f"{fn}({n})")
for k in sorted(c):
    print(f"{k}: {c[k]} literals in {len(fns[k])} functions\n  " + ", ".join(fns[k]))
print("total", sum(c.values()))
