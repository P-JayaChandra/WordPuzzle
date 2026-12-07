# WordVerse Milestone 3 — Community & Social Hub

## Overview

Milestone 3 adds a database-backed community layer to the existing Flask application. It reuses the existing `Friendship`, `UserNotification`, profile, and authentication systems rather than creating duplicate account or notification infrastructure.

## Delivered features

### Friend connections
- Search active players by partial username or display name.
- Send pending friend requests.
- Accept or decline incoming requests.
- Automatically accept a reciprocal pending request.
- Remove a connection in both directions.
- Prevent self-requests, duplicate requests, and unauthorized responses.
- Send in-app notifications for request and response events.

### Activity feed
- Append-only activity records.
- Private, friends-only, and public visibility.
- Feed query includes the current player, public activity, and accepted friends' friends-only activity.
- Stable newest-first ordering and bounded page size.

### Word clubs
- Create public and private clubs.
- Unique human-readable club slugs and private invite codes.
- Owner membership is created atomically with the club.
- Join public clubs or private clubs with an invite code.
- Enforce member limits and prevent duplicate membership.
- Club wall with validated text posts.
- Members-only club detail and posting.
- Owners cannot accidentally leave and orphan a club.

### Interface
- Responsive community dashboard.
- Player search and friend request controls.
- Incoming/outgoing request lists.
- Club creation and discovery.
- Private invite-code entry.
- Club wall and activity feed.
- Community navigation entry for signed-in players.

## Routes

- `GET /community/`
- `POST /community/friends/request/<target_id>`
- `POST /community/friends/respond/<request_id>`
- `POST /community/friends/remove/<friend_id>`
- `POST /community/clubs/create`
- `POST /community/clubs/join/<club_id>`
- `POST /community/clubs/join-code`
- `GET /community/clubs/<slug>`
- `POST /community/clubs/<slug>/post`
- `POST /community/clubs/<slug>/leave`

All mutating browser routes are authenticated and use Flask-WTF CSRF protection.

## Database additions

- `word_clubs`
- `word_club_members`
- `word_club_posts`
- `social_activities`

Existing `friendships` and `user_notifications` tables are reused.

## Testing

The milestone includes service-level tests for relationship rules, activity visibility, club membership, invite codes, member limits, and post validation, plus route-level tests for authentication and core HTTP flows.

Run after installing `requirements.txt`:

```bash
python -m pytest tests/unit/test_social_service.py -v
python -m pytest tests/integration/test_social_routes.py -v
python -m pytest tests -v
```

## Offline and key-free

No external social API, email provider, realtime service, or API key is required. The feed refreshes with the page request; websocket/live-push delivery is intentionally left for a later infrastructure milestone.
