# Sequence Diagrams

## UC1: Station search by postal code

```mermaid
sequenceDiagram
    actor User
    participant UI as Streamlit UI (main.py)
    participant UC1 as StationSearchByPostalCodeUseCase
    participant PC as PostalCode VO
    participant GEO as PostalCodeGeoRepository
    participant REP as ChargingStationRepository
    participant AV as AvailabilityService
    participant RS as RatingSummaryPort (ACL)

    User->>UI: enter postal code + click Search
    UI->>UC1: execute(postal_code)
    UC1->>PC: validate(postal_code)
    UC1->>GEO: load_postal_codes_set()/load_centroids()
    UC1->>REP: load()
    loop for each station
      UC1->>AV: compute(station)
      UC1->>RS: get_average_rating(station_id)
    end
    UC1-->>UI: StationSearchResultDTO
    UI-->>User: map + table
```

## UC2: Rate charging station

```mermaid
sequenceDiagram
    actor User
    participant UI as Streamlit UI (main.py)
    participant UC2 as SubmitRatingUseCase
    participant VAL as RatingValidationService
    participant PF as ProfanityFilter
    participant RR as RatingsRepository
    participant SR as StationStatsRepository
    participant AGG as StationRatingAggregate
    participant UP as UserProfileRepository
    participant BS as BadgeService

    User->>UI: choose station + enter stars/review
    UI->>UC2: execute(user_id, station_id, stars, review, attestation)
    UC2->>VAL: validate (eligibility/stars/review)
    UC2->>RR: count_user_ratings_on_date()
    UC2->>PF: contains_profanity(review)
    UC2->>RR: get_by_user_and_station()
    UC2->>SR: get_or_create(station_id)
    UC2->>AGG: add_rating(rating)
    AGG-->>UC2: stats updated
    UC2->>RR: add(rating)
    UC2->>SR: save(stats)
    UC2->>UP: get_or_create(user_id)
    UC2->>UP: save(profile with points)
    UC2->>BS: evaluate(profile)
    UC2-->>UI: SubmitRatingResultDTO
    UI-->>User: success + points/badges
```
