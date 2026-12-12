{% snapshot restaurants_snapshot %}

{{ config(
    target_schema='SNAPSHOTS',
    unique_key='restaurant_id',
    strategy='timestamp',
    updated_at='updated_at'
) }}

-- Snapshot the raw source, not a staging model:
-- we want the true history of what the source system said.
SELECT * FROM {{ source('raw', 'restaurants') }}

{% endsnapshot %}