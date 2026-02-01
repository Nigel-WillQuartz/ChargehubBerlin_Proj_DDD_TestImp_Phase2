from __future__ import annotations

import folium
import streamlit as st
from streamlit_folium import folium_static

from config import DEFAULT_CONFIG

from src.station.application.use_cases.search_by_postal_code import (
    StationSearchByPostalCodeUseCase,
)
from src.station.application.use_cases.select_station import SelectStationUseCase
from src.station.infrastructure.acl.rating_summary_acl import RatingSummaryACL
from src.station.infrastructure.repositories.charging_station_repository import (
    ChargingStationRepository,
)
from src.station.infrastructure.repositories.postal_code_geo_repository import (
    PostalCodeGeoRepository,
)
from src.rating.application.use_cases.list_ratings import ListStationRatingsUseCase
from src.rating.application.use_cases.submit_rating import SubmitRatingUseCase
from src.rating.infrastructure.repositories.sqlite_repositories import (
    SqliteRatingsRepository,
    SqliteStationStatsRepository,
    SqliteUserProfileRepository,
)
from src.shared.paths import ProjectPaths
from src.shared.persistence.sqlite_db import connect, init_schema

# Shared Kernel (Auth)
from src.auth.application.use_cases.login import LoginUseCase
from src.auth.application.use_cases.signup import SignUpUseCase
from src.auth.application.use_cases.admin_workflow import (
    ApproveUserUseCase,
    ListPendingUsersUseCase,
    RejectUserUseCase,
)
from src.auth.domain.entities.user import UserRole
from src.auth.infrastructure.repositories.sqlite_user_repository import SqliteUserRepository


def _init_dependencies(project_paths: ProjectPaths):
    # --- Station Discovery Context ---
    station_repo = ChargingStationRepository(csv_path=project_paths.datasets_dir / DEFAULT_CONFIG.stations_csv)
    postal_geo_repo = PostalCodeGeoRepository(geodata_csv_path=project_paths.datasets_dir / DEFAULT_CONFIG.postal_centroids_csv)

    # --- Rating Management Context (SQLite) ---
    con = connect(project_paths.sqlite_db_path)
    init_schema(con)

    ratings_repo = SqliteRatingsRepository(con)
    station_stats_repo = SqliteStationStatsRepository(con)
    user_profile_repo = SqliteUserProfileRepository(con)

    # --- Auth (Shared Kernel) ---
    users_repo = SqliteUserRepository(con)
    signup_uc = SignUpUseCase(users=users_repo)
    login_uc = LoginUseCase(users=users_repo)
    list_pending_users_uc = ListPendingUsersUseCase(users=users_repo)
    approve_user_uc = ApproveUserUseCase(users=users_repo)
    reject_user_uc = RejectUserUseCase(users=users_repo)

    # Context mapping via ACL: Station Discovery reads rating summaries from Rating context
    rating_summary = RatingSummaryACL(station_stats_repo=station_stats_repo)

    # Use cases
    uc1 = StationSearchByPostalCodeUseCase(
        station_repo=station_repo,
        postal_geo_repo=postal_geo_repo,
        rating_summary=rating_summary,
        radius_km=DEFAULT_CONFIG.search_radius_km,
    )
    select_station_uc = SelectStationUseCase(station_repo=station_repo)

    submit_rating_uc = SubmitRatingUseCase(
        ratings_repo=ratings_repo,
        station_stats_repo=station_stats_repo,
        user_profile_repo=user_profile_repo,
        daily_limit=DEFAULT_CONFIG.daily_rating_limit,
    )
    list_ratings_uc = ListStationRatingsUseCase(ratings_repo=ratings_repo)

    return {
        "uc1": uc1,
        "select_station_uc": select_station_uc,
        "submit_rating_uc": submit_rating_uc,
        "list_ratings_uc": list_ratings_uc,
        "station_stats_repo": station_stats_repo,
        "station_repo": station_repo,
        "signup_uc": signup_uc,
        "login_uc": login_uc,
        "list_pending_users_uc": list_pending_users_uc,
        "approve_user_uc": approve_user_uc,
        "reject_user_uc": reject_user_uc,
    }


@st.cache_resource
def get_deps():
    paths = ProjectPaths.from_file(__file__)
    return _init_dependencies(paths)


def render_map(stations, center_lat: float = 52.52, center_lon: float = 13.405, zoom: int = 13):
    m = folium.Map(location=[center_lat, center_lon], zoom_start=zoom)

    for s in stations:
        tooltip = (
            f"<b>{s.name}</b><br/>"
            f"{s.address}, {s.postal_code} {s.city}<br/>"
            f"Points: {s.charging_points}<br/>"
            f"Availability: {s.availability.category} (score {s.availability.score:.2f})<br/>"
            f"Avg Rating: {s.average_rating:.1f} ⭐"
        )
        folium.Marker(
            location=[s.lat, s.lon],
            tooltip=folium.Tooltip(tooltip, sticky=True),
            icon=folium.Icon(color=s.availability.pin_color, icon="flash", prefix="fa"),
        ).add_to(m)

    return m


def _get_auth() -> dict | None:
    return st.session_state.get("auth")


def _set_auth(*, user_pk: str, email: str, role: str) -> None:
    st.session_state["auth"] = {"user_pk": user_pk, "email": email, "role": role}


def _logout() -> None:
    st.session_state.pop("auth", None)
    st.session_state.pop("search_result", None)


def _render_login_signup(*, signup_uc: SignUpUseCase, login_uc: LoginUseCase) -> None:
    st.subheader("Login")
    tab_login, tab_signup = st.tabs(["Log in", "Sign up"])

    with tab_login:
        email = st.text_input("Email", key="login_email")
        pwd = st.text_input("Password", type="password", key="login_pwd")
        if st.button("Log in", type="primary"):
            try:
                res = login_uc.execute(email=email, password=pwd)
                _set_auth(user_pk=res.user_pk, email=res.email, role=res.role.value)
                st.rerun()
            except Exception as e:
                st.error(str(e))

        st.caption("Demo admin: admin@berlin.de / 123")

    with tab_signup:
        email = st.text_input("Email", key="signup_email")
        pwd = st.text_input("Password", type="password", key="signup_pwd")
        role_str = st.selectbox("Role", [UserRole.RESIDENT.value, UserRole.OPERATOR.value], key="signup_role")
        if st.button("Create account"):
            try:
                res = signup_uc.execute(email=email, password=pwd, role=UserRole(role_str))
                if res.status.value == "pending":
                    st.success("Account created. Operator accounts require admin approval (pending).")
                else:
                    st.success("Account created and approved. You can log in now.")
            except Exception as e:
                st.error(str(e))


def _render_ratings_dashboard(*, station_stats_repo: SqliteStationStatsRepository, station_repo: ChargingStationRepository):
    st.subheader("Ratings dashboard")
    min_ratings = st.slider("Minimum ratings per station", 0, 20, 1)

    stats = station_stats_repo.list_all(min_ratings=min_ratings)
    if not stats:
        st.info("No ratings data yet.")
        return

    # Map station_id -> display_name (from station register)
    try:
        stations = station_repo.load()
        id_to_name = {s.station_id: s.display_name for s in stations}
    except Exception:
        id_to_name = {}

    rows = []
    for s in stats:
        avg = s.average_rating
        rows.append(
            {
                "station_id": s.station_id,
                "station": id_to_name.get(s.station_id, "(unknown)"),
                "total_ratings": s.total_ratings,
                "avg_rating": round(avg, 2),
            }
        )
    st.dataframe(rows, use_container_width=True, hide_index=True)


def _render_admin_panel(
    *,
    list_pending_users_uc: ListPendingUsersUseCase,
    approve_user_uc: ApproveUserUseCase,
    reject_user_uc: RejectUserUseCase,
):
    st.subheader("Admin panel")
    st.caption("Approve or reject operator registration requests.")

    pending = list_pending_users_uc.execute(role=UserRole.OPERATOR)
    if not pending:
        st.success("No pending operator requests.")
        return

    for u in pending:
        c1, c2, c3 = st.columns([5, 1, 1])
        with c1:
            st.write(f"**{u.email}** · requested role: `{u.role.value}` · id: `{u.user_pk}`")
        with c2:
            if st.button("Approve", key=f"approve_{u.user_pk}"):
                approve_user_uc.execute(user_pk=u.user_pk)
                st.rerun()
        with c3:
            if st.button("Reject", key=f"reject_{u.user_pk}"):
                reject_user_uc.execute(user_pk=u.user_pk)
                st.rerun()


def main():
    st.set_page_config(page_title="ChargeHub Berlin", layout="wide")
    st.title("ChargeHub Berlin")
    st.caption("UC1: Nearest/within-radius station search by Berlin postal code · UC2: Rate a charging station")

    deps = get_deps()
    uc1 = deps["uc1"]
    select_station_uc = deps["select_station_uc"]
    submit_rating_uc = deps["submit_rating_uc"]
    list_ratings_uc = deps["list_ratings_uc"]
    station_stats_repo = deps["station_stats_repo"]
    station_repo = deps["station_repo"]
    signup_uc = deps["signup_uc"]
    login_uc = deps["login_uc"]
    list_pending_users_uc = deps["list_pending_users_uc"]
    approve_user_uc = deps["approve_user_uc"]
    reject_user_uc = deps["reject_user_uc"]

    auth = _get_auth()
    if auth is None:
        _render_login_signup(signup_uc=signup_uc, login_uc=login_uc)
        return

    # --- Sidebar ---
    st.sidebar.header("Session")
    st.sidebar.write(f"**{auth['email']}**")
    st.sidebar.caption(f"Role: `{auth['role']}`")
    if st.sidebar.button("Log out"):
        _logout()
        st.rerun()

    st.sidebar.divider()
    menu = ["Station search", "Ratings"]
    if auth["role"] == UserRole.ADMIN.value:
        menu.append("Admin")
    page = st.sidebar.radio("Navigate", menu, index=0)

    # optional auto-refresh (availability pins)
    st.sidebar.divider()
    auto_refresh = st.sidebar.toggle("Auto refresh availability (30s)", value=False)
    if auto_refresh:
        try:
            from streamlit_autorefresh import st_autorefresh  # type: ignore

            st_autorefresh(interval=30_000, key="availability_refresh")
        except Exception:
            st.sidebar.info("Auto refresh requires 'streamlit-autorefresh'.")

    if page == "Admin":
        _render_admin_panel(
            list_pending_users_uc=list_pending_users_uc,
            approve_user_uc=approve_user_uc,
            reject_user_uc=reject_user_uc,
        )
        return

    if page == "Ratings":
        _render_ratings_dashboard(station_stats_repo=station_stats_repo, station_repo=station_repo)
        st.divider()
        st.caption("Tip: Residents can submit ratings from the Station search page.")
        return

    # --- Station search page (UC1) ---
    st.sidebar.header("Search")
    postal_code = st.sidebar.text_input(
        "Berlin postal code (e.g., 10115)", value=st.session_state.get("postal_code", "10115")
    )
    st.session_state["postal_code"] = postal_code
    if st.sidebar.button("Search stations"):
        try:
            result = uc1.execute(postal_code)
            st.session_state["search_result"] = result
        except Exception as e:
            st.sidebar.error(str(e))

    result = st.session_state.get("search_result")
    col_left, col_right = st.columns([2, 1])

    with col_left:
        st.subheader("Station Map")
        if not result:
            st.info("Enter a Berlin postal code and click 'Search stations'.")
        else:
            st.write(
                f"Found **{len(result.stations)}** stations within {DEFAULT_CONFIG.search_radius_km:.1f} km for PLZ **{result.postal_code}**. "
                f"Green={result.count_green}, Red={result.count_red}, Gray={result.count_gray}"
            )

            if result.stations:
                center_lat = result.stations[0].lat
                center_lon = result.stations[0].lon
                zoom = 14
            else:
                center_lat, center_lon, zoom = 52.52, 13.405, 12

            m = render_map(result.stations, center_lat=center_lat, center_lon=center_lon, zoom=zoom)
            folium_static(m, width=900, height=600)

            st.subheader("Stations")
            station_rows = [
                {
                    "station_id": s.station_id,
                    "name": s.name,
                    "availability": s.availability.category,
                    "distance_km": round(s.distance_km, 2),
                    "avg_rating": round(s.average_rating, 2),
                    "points": s.charging_points,
                }
                for s in result.stations
            ]
            st.dataframe(station_rows, use_container_width=True, hide_index=True)

    with col_right:
        st.subheader("Station Details")
        if not result or not result.stations:
            st.info("Search first, then select a station.")
            return

        options = {
            f"{s.name} · {s.address} · {s.availability.category} · {s.average_rating:.1f}⭐": s
            for s in result.stations
        }
        selected_label = st.selectbox("Select a station", list(options.keys()), index=0)
        selected = options[selected_label]

        detail, nav = select_station_uc.execute(selected.station_id, distance_km=selected.distance_km)
        st.markdown(
            f"**{detail.name}**  \n"
            f"{detail.address}, {detail.postal_code} {detail.city}  \n"
            f"Status: {detail.status} · Charging points: {detail.charging_points}  \n"
            f"Average rating: **{selected.average_rating:.1f} ⭐**"
        )
        if nav:
            st.write(
                f"Distance: {nav.distance_km:.2f} km · Walking: ~{nav.walking_time_min} min · Driving: ~{nav.driving_time_min} min"
            )

        st.divider()

        # --- UC2: Rating ---
        # Residents can rate stations as part of UC2.
        # Admin can also rate for demo purposes; Operators remain view-only.
        st.subheader("Rate this station")
        if auth["role"] == UserRole.OPERATOR.value:
            st.info("Operators have view-only access and cannot submit ratings.")
        else:
            charged_recently = st.checkbox("I charged at this station within the last 30 days", value=False)
            stars = st.slider("Stars", min_value=1, max_value=5, value=4, step=1)
            review = st.text_area("Review (optional, max 500 chars; required for 1-star)", max_chars=500, height=120)

            if st.button("Submit rating"):
                try:
                    res = submit_rating_uc.execute(
                        # Use email as the reviewer identifier to keep the UI readable.
                        user_id=auth["email"],
                        station_id=selected.station_id,
                        stars=int(stars),
                        review=review,
                        charged_within_last_30_days=charged_recently,
                    )
                    st.success(f"Thanks! Rating published. You earned {res.points_awarded} points.")
                    if res.is_flagged:
                        st.warning("Your review was flagged for possible profanity and may be moderated.")
                    if res.badges_earned:
                        st.info("Badges earned: " + ", ".join([b.name for b in res.badges_earned]))

                    # Refresh search result to update ratings in list
                    st.session_state["search_result"] = uc1.execute(result.postal_code)

                except Exception as e:
                    st.error(str(e))

        st.divider()
        st.subheader("Latest community feedback")
        ratings = list_ratings_uc.execute(selected.station_id, limit=10)
        if not ratings:
            st.caption("No ratings yet.")
        else:
            for r in ratings:
                flag = " 🚩" if r.is_flagged else ""
                st.markdown(f"**{r.stars} ⭐** by `{r.user_id}` on {r.created_at}{flag}")
                if r.review:
                    st.write(r.review)
                st.write("---")


if __name__ == "__main__":
    main()
