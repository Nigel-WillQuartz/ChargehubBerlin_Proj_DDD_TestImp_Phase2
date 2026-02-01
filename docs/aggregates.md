# Aggregates & Invariants

## Station Discovery Context

### Aggregate Root: `ChargingStation`

**Boundary:** A single station record.

**Entities/Value Objects inside:**
- `ChargingStation` (Entity / AR)
- `PostalCode` (Value Object)
- `GeoPoint` (Value Object)

**Invariants protected:**
1. `PostalCode` is always 5 digits.
2. `GeoPoint` must have latitude/longitude values.
3. A station must have a `station_id` and basic location data.

> In practice the Aggregate is created by the repository which uses the Value Objects to validate input.

## Rating Management Context

### Aggregate Root: `StationRatingAggregate`

**Boundary:** All ratings & derived statistics belonging to a single station.

**Entities inside:**
- `Rating` (Entity)
- `StationRatingStats` (Entity; derived state)

**Invariants protected:**
1. **One rating per user per station**.
2. On each new rating, station statistics are updated (average rating changes deterministically).

**Application policies enforced outside the aggregate:**
- daily limit per user
- review length rules (1-star requires explanation)
- profanity flagging
- points/badges update (kept in the same context but not part of the station aggregate boundary)
