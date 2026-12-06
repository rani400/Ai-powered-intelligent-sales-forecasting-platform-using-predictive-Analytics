"""Tests for Module 5: Conversation Intelligence & Meeting Summarization."""
from app.services.conversation_service import SAMPLE_TRANSCRIPTS


def test_get_sample_transcripts(client):
    response = client.get('/api/conversations/samples')
    assert response.status_code == 200
    data = response.json()
    assert len(data) >= 3
    assert 'Discovery Call' in data[0]['title']


def test_summarize_and_save_interaction(client, created):
    lead_id = created['lead_id']
    payload = {
        'lead_id': lead_id,
        'title': 'Initial Architecture & Security Discussion',
        'interaction_type': 'Discovery Call',
        'raw_transcript': (
            'Sales Rep: Good morning Sam. Could you explain the data compliance needs at Sample Tech?\n'
            'Sam: We need SOC2 compliance and automated CRM sync for HubSpot. '
            'Our budget is $50,000 and we want to onboard 20 sales representatives by end of next month.\n'
            'Sales Rep: Excellent, our cloud architecture has built-in SOC2 Type II compliance.\n'
            'Sam: That sounds perfect. Please send us the security report and revised proposal.'
        )
    }
    response = client.post('/api/conversations/summarize', json=payload)
    assert response.status_code == 200
    body = response.json()
    assert body['lead_id'] == lead_id
    assert 'Sample Tech' in body['executive_summary'] or 'Sam' in body['executive_summary']
    assert len(body['key_discussion_points']) > 0
    assert len(body['action_items']) > 0
    assert body['sentiment'] in ('Positive', 'Neutral', 'Hesitant')


def test_get_interactions_for_lead(client, created):
    lead_id = created['lead_id']
    # Create an interaction
    client.post('/api/conversations/summarize', json={
        'lead_id': lead_id,
        'title': 'Discovery Call 1',
        'interaction_type': 'Discovery Call',
        'raw_transcript': SAMPLE_TRANSCRIPTS[0]['transcript']
    })
    response = client.get(f'/api/conversations/lead/{lead_id}')
    assert response.status_code == 200
    interactions = response.json()
    assert len(interactions) >= 1
    assert interactions[0]['title'] == 'Discovery Call 1'


def test_recent_activity_feed(client, created):
    lead_id = created['lead_id']
    # 1. Summarize a call
    client.post('/api/conversations/summarize', json={
        'lead_id': lead_id,
        'title': 'Demo Call',
        'interaction_type': 'Product Demo',
        'raw_transcript': SAMPLE_TRANSCRIPTS[1]['transcript']
    })
    # 2. Trigger a dry-run CRM sync
    client.post(f'/api/crm/sync/hubspot/{lead_id}', json={'dry_run': True})

    response = client.get('/api/conversations/recent')
    assert response.status_code == 200
    feed = response.json()
    assert len(feed) >= 2
    types = [item['activity_type'] for item in feed]
    assert 'meeting_summary' in types
    assert 'crm_sync' in types

