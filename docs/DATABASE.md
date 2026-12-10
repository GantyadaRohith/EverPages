# EverPages — MongoDB schema

## Principles

- MongoDB only, accessed with the PyMongo Async API (`AsyncMongoClient`).
- All timestamps are timezone-aware UTC datetimes.
- References use `ObjectId`. Contributions and media are separate collections,
  never unbounded arrays inside a diary.
- Only token hashes are stored. Sessions and verification tokens expire through
  TTL indexes.
- Collections and indexes are created by `app/database/indexes.py` at startup
  or with `python ../scripts/init_db.py`.

## Collections

### users

| Field | Type | Notes |
| --- | --- | --- |
| `_id` | ObjectId | primary key |
| `email` | string | unique, lower-cased |
| `username` | string | unique, lower-cased |
| `display_name` | string | shown in the UI |
| `password_hash` | string | Argon2id |
| `avatar_url`, `bio`, `timezone` | optional | profile |
| `is_verified`, `is_active` | bool | account state |
| `created_at`, `updated_at`, `last_login_at` | UTC datetime | |

Indexes: `uniq_users_email`, `uniq_users_username`, `users_created_at_desc`,
`users_active_created`.

### diaries

`owner_id` (ObjectId → users), `title`, `slug` (unique), `description`,
`cover_theme`, `privacy` (private/unlisted/public), `status`,
`contribution_count`, timestamps.

Indexes: unique slug, `owner_id + created_at`, `owner_id + status`,
`privacy + updated_at`.

### contributions

One entry per friend per diary. `diary_id`, `author_id` (nullable for
anonymous), `author_name`, `entry_type`, `title`, `content`, `media_ids`
(bounded to 10 ObjectIds), `status`, timestamps.

Indexes: `diary_id + created_at`, `author_id + created_at`,
`diary_id + status + created_at`, and a partial unique index on
`diary_id + author_id` for signed-in authors.

### media

Metadata only; bytes live in object storage. `owner_id`, optional `diary_id`
and `contribution_id`, `media_type`, `storage_key` (unique), `mime_type`,
`size_bytes`, dimensions.

Indexes: unique `storage_key`, `owner_id + created_at`, partial indexes on
`diary_id` and `contribution_id`.

### time_capsules

`owner_id`, `diary_id`, `title`, `unlock_at`, `is_unlocked`, timestamps.

Indexes: `owner_id + unlock_at`, `diary_id`, `unlock_at + is_unlocked`
(scheduler scan).

### future_letters

`author_id`, optional `diary_id`, `recipient_email`, `subject`, `body`,
`deliver_at`, `status`, timestamps.

Indexes: `author_id + deliver_at`, `deliver_at + status`, `diary_id`.

### notifications

`user_id`, `type`, `title`, `body`, `link`, `read_at`, `created_at`.

Indexes: `user_id + created_at`, `user_id + read_at + created_at`, and a TTL
index that removes notifications after 90 days.

### reports

`reporter_id`, `target_type`, `target_id`, `reason`, `details`, `status`,
`resolved_by`, timestamps.

Indexes: `status + created_at`, `target_type + target_id`,
`reporter_id + created_at`, unique `reporter_id + target_type + target_id`.

### sessions

`token_hash` (unique), `user_id`, `user_agent`, `ip_address`, `created_at`,
`last_seen_at`, `expires_at`.

Indexes: unique `token_hash`, `user_id + last_seen_at`, TTL on `expires_at`
(`expireAfterSeconds: 0`).

### verification_tokens

`token_hash` (unique), `user_id`, `purpose`
(`email_verification` / `password_reset`), `created_at`, `expires_at`,
`used_at`.

Indexes: unique `token_hash`, `user_id + purpose`, TTL on `expires_at`.

## Verification

`python ../scripts/init_db.py` prints the collections and index counts it
created. The test suite asserts that every collection has an index definition
and that the TTL indexes exist in the live database.
