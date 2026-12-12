import io
from unittest.mock import patch
from langchain_core.messages import AIMessage
import pytest

from app.agents.graph import execute_multi_agent_query
from app.services.analytics_service import analyze_dataframe_and_build_chart
from app.services.sql_security import SQLValidationError, validate_and_prepare_sql


def _register(client, email: str, org_name: str, password: str = "StrongPass123!"):
    resp = client.post(
        "/api/auth/register",
        json={
            "email": email,
            "password": password,
            "full_name": "Test Admin",
            "organization_name": org_name,
        },
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


def test_auth_rbac_and_org_isolation(client):
    org_a = _register(client, "admin_a@example.com", "Alpha Retail")
    org_b = _register(client, "admin_b@example.com", "Beta Retail")
    headers_a = {"Authorization": f"Bearer {org_a['access_token']}"}
    headers_b = {"Authorization": f"Bearer {org_b['access_token']}"}

    # Login check
    login_resp = client.post("/api/auth/login", json={"email": "admin_a@example.com", "password": "StrongPass123!"})
    assert login_resp.status_code == 200
    bad_login = client.post("/api/auth/login", json={"email": "admin_a@example.com", "password": "wrong"})
    assert bad_login.status_code == 401

    # Seed demo data only for Org A
    seed_resp = client.post("/api/auth/demo-seed", headers=headers_a)
    assert seed_resp.status_code == 200
    assert seed_resp.json()["status"] == "seeded"

    # Org A sees products, Org B sees 0 products (strict tenant isolation)
    prods_a = client.get("/api/inventory/products", headers=headers_a).json()
    prods_b = client.get("/api/inventory/products", headers=headers_b).json()
    assert prods_a["total"] >= 10
    assert prods_b["total"] == 0

    # Add team members with distinct roles in Org A
    inv_mgr = client.post(
        "/api/settings/team",
        headers=headers_a,
        json={
            "email": "inv_mgr@example.com",
            "full_name": "Inv Manager",
            "password": "Password123!",
            "role_name": "INVENTORY_MANAGER",
        },
    )
    assert inv_mgr.status_code == 201

    approver = client.post(
        "/api/settings/team",
        headers=headers_a,
        json={
            "email": "approver@example.com",
            "full_name": "PO Approver",
            "password": "Password123!",
            "role_name": "APPROVER",
        },
    )
    assert approver.status_code == 201

    analyst = client.post(
        "/api/settings/team",
        headers=headers_a,
        json={
            "email": "analyst@example.com",
            "full_name": "Data Analyst",
            "password": "Password123!",
            "role_name": "ANALYST",
        },
    )
    assert analyst.status_code == 201

    # Verify ANALYST cannot create a product
    analyst_tok = client.post("/api/auth/login", json={"email": "analyst@example.com", "password": "Password123!"}).json()["access_token"]
    forbidden_create = client.post(
        "/api/inventory/products",
        headers={"Authorization": f"Bearer {analyst_tok}"},
        json={"name": "Blocked SKU", "sku": "BLK-1", "purchase_price": 10, "selling_price": 20},
    )
    assert forbidden_create.status_code == 403

    # Verify logout revokes existing JWT token server-side
    assert client.post("/api/auth/logout", headers={"Authorization": f"Bearer {analyst_tok}"}).status_code == 200
    assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {analyst_tok}"}).status_code == 401
    # Re-login analyst for subsequent tests
    analyst_tok = client.post("/api/auth/login", json={"email": "analyst@example.com", "password": "Password123!"}).json()["access_token"]
    assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {analyst_tok}"}).status_code == 200


def test_inventory_crud_and_csv_import(client):
    login = client.post("/api/auth/login", json={"email": "admin_a@example.com", "password": "StrongPass123!"}).json()
    headers = {"Authorization": f"Bearer {login['access_token']}"}

    # Create, Update, Delete Product
    created = client.post(
        "/api/inventory/products",
        headers=headers,
        json={
            "name": "Enterprise Monitor Arm",
            "sku": "SKU-TEST-900",
            "category_name": "Workstation Gear",
            "purchase_price": 45.0,
            "selling_price": 99.0,
            "current_stock": 30,
            "reorder_level": 10,
            "lead_time_days": 5,
        },
    )
    assert created.status_code == 201
    prod_id = created.json()["id"]

    updated = client.patch(f"/api/inventory/products/{prod_id}", headers=headers, json={"current_stock": 42})
    assert updated.status_code == 200
    assert updated.json()["current_stock"] == 42

    detail = client.get(f"/api/inventory/products/{prod_id}", headers=headers)
    assert detail.status_code == 200
    assert detail.json()["product"]["sku"] == "SKU-TEST-900"

    deleted = client.delete(f"/api/inventory/products/{prod_id}", headers=headers)
    assert deleted.status_code == 204

    # CSV Import with duplicate detection & validation error
    csv_bytes = (
        b"name,sku,category,purchase_price,selling_price,current_stock,reorder_level\n"
        b"CSV Valid Widget,SKU-CSV-1,Electronics & Audio,12.5,29.99,50,15\n"
        b"CSV Valid Widget Dup,SKU-CSV-1,Electronics & Audio,12.5,29.99,50,15\n"
        b",SKU-MISSING-NAME,Electronics & Audio,10,20,5,5\n"
    )
    imp = client.post(
        "/api/data-sources/import/products",
        headers=headers,
        files={"file": ("products.csv", io.BytesIO(csv_bytes), "text/csv")},
    )
    assert imp.status_code == 200, imp.text
    res = imp.json()
    assert res["imported_rows"] == 1
    assert res["skipped_duplicates"] == 1
    assert res["error_count"] >= 1


def test_sql_security_validator_and_templates(client):
    # Dangerous queries must be rejected
    for bad_sql in [
        "DELETE FROM products WHERE organization_id = :org_id",
        "DROP TABLE sales",
        "UPDATE inventory SET quantity_on_hand = 999 WHERE organization_id = :org_id",
        "SELECT * FROM users WHERE organization_id = :org_id",
        "SELECT * FROM products",  # missing :org_id
        "SELECT * FROM products WHERE organization_id = :org_id; DROP TABLE products",
        "SELECT * FROM products WHERE organization_id = :org_id -- comment",
    ]:
        with pytest.raises(SQLValidationError):
            validate_and_prepare_sql(bad_sql)

    good = validate_and_prepare_sql("SELECT name, sku FROM products WHERE organization_id = :org_id")
    assert "LIMIT" in good

    # Verified SQL template execution + chart generation
    login = client.post("/api/auth/login", json={"email": "analyst@example.com", "password": "Password123!"}).json()
    headers = {"Authorization": f"Bearer {login['access_token']}"}
    tpl_resp = client.post("/api/analyst/templates/top_products", headers=headers)
    assert tpl_resp.status_code == 200, tpl_resp.text
    msg = tpl_resp.json()["message"]
    assert msg["chart_config"]["type"] in ("bar", "pie", "table")
    assert len(msg["data_preview"]) > 0

    # Without LLM key, natural-language query returns explicit 422 configuration error (never fake AI!)
    nl_resp = client.post("/api/analyst/query", headers=headers, json={"question": "Top 5 products?"})
    assert nl_resp.status_code == 422
    assert nl_resp.json()["detail"]["code"] == "LLM_NOT_CONFIGURED"

    # Pandas chart selector verification
    chart_res = analyze_dataframe_and_build_chart(
        [{"sale_day": "2026-12-01", "revenue": 1200.0}, {"sale_day": "2026-12-02", "revenue": 1500.0}],
        question="Show daily revenue trend",
    )
    assert chart_res["chart_config"]["type"] in ("line", "area")


def test_forecasting_and_purchase_order_approval_workflow(client):
    inv_tok = client.post("/api/auth/login", json={"email": "inv_mgr@example.com", "password": "Password123!"}).json()["access_token"]
    app_tok = client.post("/api/auth/login", json={"email": "approver@example.com", "password": "Password123!"}).json()["access_token"]

    inv_headers = {"Authorization": f"Bearer {inv_tok}"}
    app_headers = {"Authorization": f"Bearer {app_tok}"}

    # 1. Forecasting returns real ML/stats models & risk levels
    forecasts = client.get("/api/forecast/stockouts", headers=inv_headers)
    assert forecasts.status_code == 200
    items = forecasts.json()
    assert len(items) >= 10
    assert any(i["risk_level"] in ("Critical", "High") for i in items)
    assert all(i["model_used"] and i["explanation"] for i in items)

    # 2. Draft PO from forecast
    draft_resp = client.post(
        "/api/forecast/draft-po",
        headers=inv_headers,
        json={"include_risk_levels": ["Critical", "High"]},
    )
    assert draft_resp.status_code == 201, draft_resp.text
    po_id = draft_resp.json()["purchase_order_id"]
    assert draft_resp.json()["status"] == "Pending Approval"

    # 3. INVENTORY_MANAGER cannot approve PO (RBAC enforced)
    unauth_approve = client.post(f"/api/orders/{po_id}/approve", headers=inv_headers, json={"comment": "Self approve"})
    assert unauth_approve.status_code == 403

    # 4. Cannot send PO before approval
    early_send = client.post(f"/api/orders/{po_id}/send", headers=inv_headers)
    assert early_send.status_code == 403

    # 5. APPROVER approves PO
    approved = client.post(f"/api/orders/{po_id}/approve", headers=app_headers, json={"comment": "Approved for Q4 stock."})
    assert approved.status_code == 200
    assert approved.json()["status"] == "Approved"
    assert len(approved.json()["approval_history"]) >= 2

    # 6. Send & Receive updates inventory
    sent = client.post(f"/api/orders/{po_id}/send", headers=inv_headers)
    assert sent.status_code == 200
    assert sent.json()["status"] == "Sent"

    received = client.post(f"/api/orders/{po_id}/receive", headers=inv_headers)
    assert received.status_code == 200
    assert received.json()["status"] == "Received"


def test_logistics_ortools_route_optimization(client):
    login = client.post("/api/auth/login", json={"email": "admin_a@example.com", "password": "StrongPass123!"}).json()
    headers = {"Authorization": f"Bearer {login['access_token']}"}

    overview = client.get("/api/logistics/overview", headers=headers).json()
    sf_wh = overview["warehouses"][0]
    orders = overview["orders"][:4]
    destinations = [
        {
            "name": o["customer_name"],
            "address": o["delivery_address"],
            "latitude": o["latitude"],
            "longitude": o["longitude"],
            "demand_units": 15,
            "order_id": o["id"],
        }
        for o in orders
    ]

    opt = client.post(
        "/api/logistics/optimize",
        headers=headers,
        json={
            "warehouse_id": sf_wh["id"],
            "name": "Bay Area Morning Run",
            "destinations": destinations,
            "vehicle_capacity": 200,
            "return_to_depot": True,
            "save_plan": True,
        },
    )
    assert opt.status_code == 200, opt.text
    plan = opt.json()
    assert plan["optimized_distance_km"] > 0
    assert plan["optimized_distance_km"] <= plan["original_distance_km"]
    assert len(plan["optimized_sequence"]) == len(destinations) + 2


def test_persistent_memory_run1_vs_run2_improvement(client):
    login = client.post("/api/auth/login", json={"email": "admin_a@example.com", "password": "StrongPass123!"}).json()
    headers = {"Authorization": f"Bearer {login['access_token']}"}

    demo_resp = client.post(
        "/api/memory/demo",
        headers=headers,
        json={"feedback_text": "Maintain 10 days of safety stock instead of the default 5 days."},
    )
    assert demo_resp.status_code == 200, demo_resp.text
    data = demo_resp.json()

    # Run 1 used 5 days; Run 2 retrieved 10 days from persistent BusinessPreference + Memory
    assert data["run1"]["safety_stock_days"] == 5
    assert data["run2"]["safety_stock_days"] == 10
    assert data["comparison"]["safety_stock_days_delta"] == 5
    assert data["comparison"]["total_units_delta"] > 0
    assert len(data["run2"]["memories_retrieved"]) > 0

    # Verify memory persists in overview & semantic search
    mem_ov = client.get("/api/memory/overview", headers=headers).json()
    assert mem_ov["total_memories"] >= 2
    assert any(p["pref_key"] == "safety_stock_days" and p["pref_value"] == "10" for p in mem_ov["preferences"])


def test_langgraph_multi_agent_pipeline_with_mocked_llm(client, db_session_factory):
    login = client.post("/api/auth/login", json={"email": "admin_a@example.com", "password": "StrongPass123!"}).json()
    org_id = login["user"]["organization_id"]
    user_id = login["user"]["id"]

    class FakeStructuredLLM:
        def __init__(self, schema):
            self.schema = schema

        def invoke(self, _messages):
            if self.schema.__name__ == "IntentDecision":
                return self.schema(intent="analyst", reasoning="User asks for top selling products.")
            return self.schema(
                query_plan="Aggregate sale_items joined with products for organization.",
                sql_query=(
                    "SELECT p.name, SUM(si.quantity) AS units "
                    "FROM sale_items si JOIN products p ON si.product_id = p.id "
                    "WHERE si.organization_id = :org_id AND p.organization_id = :org_id "
                    "GROUP BY p.id, p.name ORDER BY units DESC LIMIT 5"
                ),
            )

    class FakeLLM:
        def with_structured_output(self, schema):
            return FakeStructuredLLM(schema)

        def invoke(self, _messages):
            return AIMessage(content="Top selling products calculated from verified database sales records.")

    db = db_session_factory()
    try:
        with patch("app.agents.graph.get_chat_model", return_value=(FakeLLM(), "mock/test-llm")):
            res = execute_multi_agent_query(
                db=db,
                organization_id=org_id,
                user_id=user_id,
                question="What were our top 5 selling products?",
                thread_id="test-thread-1",
            )
        assert res["status"] == "COMPLETED", res
        assert res["intent"] == "analyst"
        assert len(res["rows"]) > 0
        assert res["chart_config"] is not None
        assert len(res["execution_steps"]) >= 5
    finally:
        db.close()
