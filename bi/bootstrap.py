"""Register dbt marts and create the local Superset dashboard once."""

import json
import os
import secrets
from pathlib import Path

import duckdb
from flask import g
from flask_login import login_user
from superset import db, security_manager
from superset.app import create_app

HOME = Path(os.environ["SUPERSET_HOME"])
SNAPSHOT = HOME / "marts.duckdb"
SLUG = "nyc-green-taxi"
TITLE = "NYC Green Taxi · 2023–2024"


def ensure_admin():
    admin = security_manager.find_user(username="admin")
    if admin:
        return admin
    password = HOME / "admin_password"
    if not password.exists():
        with password.open("x") as file:
            file.write(secrets.token_urlsafe(24) + "\n")
        password.chmod(0o600)
    admin = security_manager.add_user(
        "admin",
        "NYC",
        "Analyst",
        "admin@localhost.invalid",
        security_manager.find_role("Admin"),
        password.read_text().strip(),
    )
    if not admin:
        raise RuntimeError("Could not create local Superset admin")
    return admin


def register_marts(admin):
    # Superset's encrypted ORM fields require an initialized Flask application.
    from superset.connectors.sqla.models import SqlaTable
    from superset.models.core import Database

    database = db.session.query(Database).filter_by(database_name=TITLE).one_or_none()
    if database is None:
        database = Database(database_name=TITLE)
        db.session.add(database)
    database.set_sqlalchemy_uri(f"duckdb:///{SNAPSHOT}")
    database.expose_in_sqllab = True
    database.allow_dml = False
    database.allow_ctas = False
    database.allow_cvas = False
    database.extra = json.dumps(
        {
            "engine_params": {
                "connect_args": {
                    "read_only": True,
                    "config": {"enable_external_access": False},
                }
            }
        }
    )
    db.session.flush()
    with duckdb.connect(str(SNAPSHOT), read_only=True) as conn:
        names = [name for (name,) in conn.execute("show tables").fetchall()]
    datasets = {}
    for name in names:
        dataset = (
            db.session.query(SqlaTable)
            .filter_by(database_id=database.id, schema="main", table_name=name)
            .one_or_none()
        )
        if dataset is None:
            dataset = SqlaTable(
                database=database, schema="main", table_name=name, owners=[admin]
            )
            db.session.add(dataset)
            db.session.flush()
        dataset.fetch_metadata()
        if not dataset.columns:
            raise RuntimeError(f"Missing columns for {name}")
        datasets[name] = dataset
    return datasets


def chart(
    admin, dataset, title, sql, viz="big_number_total", dimension=None, fmt=",.0f"
):
    from superset.models.slice import Slice

    metric = {
        "expressionType": "SQL",
        "sqlExpression": sql,
        "label": title,
        "hasCustomLabel": True,
        "optionName": f"metric_{dataset.id}_{title}",
    }
    params = {
        "datasource": f"{dataset.id}__table",
        "viz_type": viz,
        "time_range": "No filter",
        "adhoc_filters": [],
        "y_axis_format": fmt,
        "row_limit": 1000,
        "color_scheme": "supersetColors",
        "show_legend": False,
    }
    if viz == "pie":
        params.update(
            metric=metric,
            groupby=[dimension],
            donut=True,
            show_labels=True,
            label_type="key_percent",
            show_legend=True,
        )
    elif dimension:
        params.update(
            metrics=[metric],
            x_axis=dimension,
            groupby=[],
            x_axis_sort_asc=True,
            time_grain_sqla="P1M",
            x_axis_time_format="%b %Y",
            truncateYAxis=False,
        )
    else:
        params.update(metric=metric, header_font_size=0.38)
    query = {
        "columns": [dimension] if dimension else [],
        "metrics": [metric],
        "time_range": "No filter",
        "row_limit": 1000,
        "orderby": [[dimension, True]] if dimension else [],
    }
    context = {
        "datasource": {"id": dataset.id, "type": "table"},
        "queries": [query],
        "result_format": "json",
        "result_type": "full",
        "form_data": params,
    }
    return Slice(
        slice_name=title,
        viz_type=viz,
        datasource_type="table",
        datasource_id=dataset.id,
        owners=[admin],
        params=json.dumps(params),
        query_context=json.dumps(context),
    )


def create_dashboard(admin, marts):
    from superset.models.dashboard import Dashboard

    if db.session.query(Dashboard).filter_by(slug=SLUG).first():
        return
    daily = marts["mart_kpi_daily"]
    monthly = marts["mart_trips_monthly"]
    rows = [
        [
            chart(admin, daily, "Поездки", "SUM(trips)"),
            chart(admin, daily, "Начислено, USD", "SUM(revenue)", fmt=",.2f"),
            chart(
                admin,
                daily,
                "Средний чек, USD",
                "SUM(revenue) / NULLIF(SUM(trips), 0)",
                fmt=",.2f",
            ),
        ],
        [
            chart(
                admin,
                monthly,
                "Поездки по месяцам",
                "SUM(trips_count)",
                "echarts_timeseries_line",
                "pickup_month",
            ),
            chart(
                admin,
                monthly,
                "Начисления по месяцам, USD",
                "SUM(total_revenue)",
                "echarts_timeseries_bar",
                "pickup_month",
            ),
        ],
        [
            chart(
                admin,
                marts["mart_revenue"],
                "Способы оплаты",
                "SUM(trips_count)",
                "pie",
                "payment_type_name",
            ),
            chart(
                admin,
                marts["mart_borough_od"],
                "Районы посадки",
                "SUM(trips_count)",
                "pie",
                "pu_borough",
            ),
        ],
    ]
    charts = [item for row in rows for item in row]
    db.session.add_all(charts)
    db.session.flush()
    root, grid = "ROOT_ID", "GRID_ID"
    layout = {
        "DASHBOARD_VERSION_KEY": "v2",
        root: {"id": root, "type": "ROOT", "children": [grid]},
        grid: {"id": grid, "type": "GRID", "children": [], "parents": [root]},
        "HEADER_ID": {"id": "HEADER_ID", "type": "HEADER", "meta": {"text": TITLE}},
    }
    for index, row in enumerate(rows):
        key = f"ROW-{index}"
        layout[grid]["children"].append(key)
        layout[key] = {
            "id": key,
            "type": "ROW",
            "parents": [root, grid],
            "children": [],
            "meta": {"background": "BACKGROUND_TRANSPARENT"},
        }
        for item in row:
            chart_id = f"CHART-{item.id}"
            layout[key]["children"].append(chart_id)
            layout[chart_id] = {
                "id": chart_id,
                "type": "CHART",
                "children": [],
                "parents": [root, grid, key],
                "meta": {
                    "chartId": item.id,
                    "sliceName": item.slice_name,
                    "uuid": str(item.uuid),
                    "width": 12 // len(row),
                    "height": 18 if index == 0 else 42,
                },
            }
    db.session.add(
        Dashboard(
            dashboard_title=TITLE,
            slug=SLUG,
            owners=[admin],
            slices=charts,
            published=True,
            position_json=json.dumps(layout),
            json_metadata="{}",
        )
    )


if __name__ == "__main__":
    with create_app().test_request_context():
        g.user = ensure_admin()
        login_user(g.user)
        datasets = register_marts(g.user)
        create_dashboard(g.user, datasets)
        db.session.commit()
        print(
            f"Registered {len(datasets)} datasets. Dashboard: /superset/dashboard/{SLUG}/"
        )
