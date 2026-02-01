# Context Mapping

## Bounded Contexts

### 1) Station Discovery Context
Purpose: discover charging stations around a Berlin postal code and display a demand-adjusted availability map.

Key domain concepts:
- ChargingStation (Aggregate Root)
- PostalCode, GeoPoint (Value Objects)
- AvailabilityStatus (Value Object)

### 2) Rating Management Context
Purpose: manage user ratings for stations, compute station statistics, and handle points + badges.

Key domain concepts:
- StationRatingAggregate (Aggregate Root)
- Rating (Entity)
- StationRatingStats (Entity)
- UserProfile (Entity)

## Integration (ACL)
Station Discovery needs only the **average rating** per station to sort results and display it on the map.

To keep contexts loosely coupled, Station Discovery depends on a **port** (`RatingSummaryPort`) and uses an **Anti-Corruption Layer** adapter:
- `RatingSummaryACL` (Station Discovery Infrastructure)
  - delegates to Rating Management's `StationStatsRepository` implementation

No Station Discovery domain object depends directly on Rating Management types.
