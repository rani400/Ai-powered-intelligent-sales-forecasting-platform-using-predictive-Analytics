"""Milestone 4 tests: Module 6 Analytics, Kanban, Snapshots, RBAC, Performance SLA, and E2E integration."""
import time


def test_analytics_overview_empty_and_populated(client, created):
    overview = client.get('/api/analytics/overview').json()
    assert overview['total_leads'] == 1
    assert overview['active_leads'] == 1
    assert overview['pipeline_value'] > 0
    assert len(overview['stage_funnel']) == 4
    assert len(overview['forecast_series']) == 6
    assert len(overview['follow_up_recommendations']) == 1


def test_analytics_snapshot_persistence(client, created):
    create_res = client.post('/api/analytics/snapshot', json={'snapshot_label': 'M4 Checkpoint'})
    assert create_res.status_code == 201
    snap = create_res.json()
    assert snap['snapshot_label'] == 'M4 Checkpoint'
    assert snap['total_leads'] == 1

    list_res = client.get('/api/analytics/snapshots')
    assert list_res.status_code == 200
    items = list_res.json()
    assert len(items) == 1
    assert items[0]['analytics_id'] == snap['analytics_id']


def test_kanban_stage_move_updates_lead_and_score(client, created):
    lead_id = created['lead_id']
    move_res = client.patch(
        f'/api/analytics/pipeline/{lead_id}/stage',
        json={'lead_status': 'Qualified', 'recompute_score': True},
    )
    assert move_res.status_code == 200
    assert move_res.json()['lead_status'] == 'Qualified'

    score_res = client.get(f'/api/scoring/{lead_id}')
    assert score_res.status_code == 200
    assert score_res.json()['score'] > 0


def test_seed_demo_pipeline_idempotent(client):
    res1 = client.post('/api/analytics/seed-demo')
    assert res1.status_code == 200
    body1 = res1.json()
    assert body1['inserted_leads'] == 10
    assert body1['total_leads'] == 10

    res2 = client.post('/api/analytics/seed-demo')
    assert res2.status_code == 200
    assert res2.json()['inserted_leads'] == 0
    assert res2.json()['total_leads'] == 10

    overview = client.get('/api/analytics/overview').json()
    assert overview['total_leads'] == 10
    assert overview['converted_leads'] >= 2
    assert overview['total_outreach_drafts'] >= 3
    assert overview['total_interactions'] >= 3
    assert overview['total_crm_syncs'] >= 3


def test_rbac_role_enforcement(client, sample):
    roles_res = client.get('/api/rbac/roles', headers={'X-User-Role': 'Viewer'})
    assert roles_res.status_code == 200
    assert roles_res.json()['current_role'] == 'Viewer'
    assert roles_res.json()['permissions']['can_write_leads'] is False

    # Viewer cannot mutate
    viewer_create = client.post('/api/leads', json=sample, headers={'X-User-Role': 'Viewer'})
    assert viewer_create.status_code == 403

    # Sales Rep can create/update but cannot delete
    rep_create = client.post('/api/leads', json=sample, headers={'X-User-Role': 'Sales Rep'})
    assert rep_create.status_code == 201
    lead_id = rep_create.json()['lead_id']

    rep_delete = client.delete(f'/api/leads/{lead_id}', headers={'X-User-Role': 'Sales Rep'})
    assert rep_delete.status_code == 403

    # Admin can delete
    admin_delete = client.delete(f'/api/leads/{lead_id}', headers={'X-User-Role': 'Admin'})
    assert admin_delete.status_code == 204

    # Unknown role rejected
    bad_role = client.get('/api/leads', headers={'X-User-Role': 'GuestHacker'})
    assert bad_role.status_code == 403


def test_performance_sla_under_five_seconds(client, created):
    lead_id = created['lead_id']

    t0 = time.perf_counter()
    assert client.post(f'/api/intelligence/{lead_id}/analyze').status_code == 201
    assert client.post(f'/api/scoring/{lead_id}/score').status_code == 201
    assert client.post('/api/outreach/generate', json={'lead_id': lead_id}).status_code == 201
    assert client.get('/api/analytics/overview').status_code == 200
    elapsed = time.perf_counter() - t0

    assert elapsed < 5.0, f'Performance SLA breached: {elapsed:.2f}s >= 5.0s'


def test_end_to_end_all_six_modules(client, sample):
    # Module 1: Create lead
    lead = client.post('/api/leads', json=sample).json()
    lid = lead['lead_id']

    # Module 2: Lead Intelligence
    assert client.post(f'/api/intelligence/{lid}/analyze').status_code == 201

    # Module 4: Lead Scoring
    assert client.post(f'/api/scoring/{lid}/score').status_code == 201

    # Module 3: AI Outreach
    assert client.post('/api/outreach/generate', json={'lead_id': lid, 'tone': 'Professional'}).status_code == 201

    # Module 5: Conversation Intelligence + CRM Dry-Run
    assert client.post('/api/conversations/summarize', json={
        'lead_id': lid,
        'title': 'E2E Discovery Call',
        'interaction_type': 'Discovery Call',
        'raw_transcript': 'Alex: We have a $50k budget and need SOC2 compliance and HubSpot CRM sync.',
    }).status_code == 200
    assert client.post(f'/api/crm/sync/hubspot/{lid}', json={'dry_run': True}).status_code == 200

    # Module 6: Analytics Overview & Snapshot
    ov = client.get('/api/analytics/overview').json()
    assert ov['total_leads'] == 1
    assert ov['total_outreach_drafts'] == 1
    assert ov['total_interactions'] == 1
    assert ov['total_crm_syncs'] == 1
    assert client.post('/api/analytics/snapshot', json={'snapshot_label': 'E2E Snapshot'}).status_code == 201
