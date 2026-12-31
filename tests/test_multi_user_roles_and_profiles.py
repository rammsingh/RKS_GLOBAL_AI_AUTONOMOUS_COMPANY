"""Tests for multi-user User ID login, password reset, profile explanation, and Admin/VP/HR promotion & demotion."""

from httpx import ASGITransport, AsyncClient
import pytest

from backend.main import create_app


@pytest.mark.asyncio
async def test_multi_user_login_reset_profile_and_admin_vp_hr_hierarchy(isolated_db):
    app = create_app()
    async with app.router.lifespan_context(app):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://testserver") as client:
            # 1. Bootstrap Founder / Admin
            boot = await client.post(
                "/api/v1/auth/bootstrap-founder",
                json={
                    "email": "founder@rksglobalai.com",
                    "full_name": "Ramakant Singh",
                    "password": "FounderPassword#2026",
                    "username": "ramakant.admin",
                },
            )
            assert boot.status_code == 201
            admin_login = await client.post(
                "/api/v1/auth/login",
                json={"identifier": "ramakant.admin", "password": "FounderPassword#2026"},
            )
            assert admin_login.status_code == 200
            admin_headers = {"Authorization": f"Bearer {admin_login.json()['access_token']}"}
            assert admin_login.json()["user"]["org_role"] == "admin"

            # 2. Admin assigns logins (User ID + Temp Password) for VP, HR, and Sales Fresher
            vp_res = await client.post(
                "/api/v1/auth/users",
                headers=admin_headers,
                json={
                    "full_name": "Arjun Verma",
                    "username": "vp.arjun",
                    "email": "arjun@rksglobalai.com",
                    "password": "TempVpPassword#2026",
                    "org_role": "vp",
                    "department_code": "MGT",
                    "job_title": "Vice President - Delivery & AI",
                    "experience_band": "10+ yr",
                    "seat_codes": ["H02"],
                    "must_reset_password": True,
                },
            )
            assert vp_res.status_code == 201
            vp_id = vp_res.json()["id"]

            hr_res = await client.post(
                "/api/v1/auth/users",
                headers=admin_headers,
                json={
                    "full_name": "Meera Nair",
                    "username": "hr.meera",
                    "email": "meera@rksglobalai.com",
                    "password": "TempHrPassword#2026",
                    "org_role": "hr",
                    "department_code": "HR",
                    "job_title": "HR Manager",
                    "experience_band": "6 yr",
                    "seat_codes": ["H10"],
                    "must_reset_password": True,
                },
            )
            assert hr_res.status_code == 201
            hr_id = hr_res.json()["id"]

            # HR creates Sales Fresher account using User ID + temp password
            hr_login = await client.post(
                "/api/v1/auth/login",
                json={"identifier": "hr.meera", "password": "TempHrPassword#2026"},
            )
            assert hr_login.status_code == 200
            assert hr_login.json()["user"]["must_reset_password"] is True
            assert hr_login.json()["user"]["default_module"] == "hr"
            hr_headers = {"Authorization": f"Bearer {hr_login.json()['access_token']}"}

            emp_res = await client.post(
                "/api/v1/auth/users",
                headers=hr_headers,
                json={
                    "full_name": "Rohit Kulkarni",
                    "username": "emp.rohit",
                    "email": "rohit@rksglobalai.com",
                    "password": "TempEmpPassword#2026",
                    "org_role": "fresher",
                    "department_code": "SAL",
                    "job_title": "Sales AI Associate",
                    "experience_band": "0-1 yr (Fresher)",
                    "must_reset_password": True,
                },
            )
            assert emp_res.status_code == 201
            emp_id = emp_res.json()["id"]
            assert emp_res.json()["default_module"] == "sales"

            # 3. Employee logs in via assigned User ID, resets password, explains profile & continues
            emp_login = await client.post(
                "/api/v1/auth/login",
                json={"identifier": "emp.rohit", "password": "TempEmpPassword#2026"},
            )
            assert emp_login.status_code == 200
            emp_data = emp_login.json()
            assert emp_data["user"]["must_reset_password"] is True
            assert emp_data["user"]["default_module"] == "sales"
            assert "sales" in emp_data["user"]["allowed_modules"]
            assert "executive" not in emp_data["user"]["allowed_modules"]
            emp_headers = {"Authorization": f"Bearer {emp_data['access_token']}"}

            pw_reset = await client.post(
                "/api/v1/auth/reset-password",
                headers=emp_headers,
                json={
                    "current_password": "TempEmpPassword#2026",
                    "new_password": "RohitPersonal#2027",
                },
            )
            assert pw_reset.status_code == 200
            assert pw_reset.json()["must_reset_password"] is False

            prof_update = await client.put(
                "/api/v1/auth/me/profile",
                headers=emp_headers,
                json={
                    "profile_summary": "Handling B2B outreach, CRM enrichment, and proposal coordination for India/UK clients.",
                    "skills": ["B2B Sales", "Sales CRM", "Lead Qualification", "Proposal Drafting"],
                },
            )
            assert prof_update.status_code == 200
            assert "B2B outreach" in prof_update.json()["profile_summary"]
            assert "Lead Qualification" in prof_update.json()["skills"]

            # Re-login with newly reset password works & must_reset_password is now False
            emp_relogin = await client.post(
                "/api/v1/auth/login",
                json={"identifier": "emp.rohit", "password": "RohitPersonal#2027"},
            )
            assert emp_relogin.status_code == 200
            assert emp_relogin.json()["user"]["must_reset_password"] is False

            # Fresher cannot promote/demote or create users
            denied_create = await client.post(
                "/api/v1/auth/users",
                headers=emp_headers,
                json={
                    "full_name": "Unauthorized",
                    "email": "unauth@rksglobalai.com",
                    "password": "TempPassword#2026",
                },
            )
            assert denied_create.status_code == 403

            # 4. HR promotes Rohit (fresher -> specialist) and transfers/promotes cleanly
            hr_promote = await client.post(
                f"/api/v1/auth/users/{emp_id}/role-change",
                headers=hr_headers,
                json={
                    "new_org_role": "specialist",
                    "new_department_code": "SAL",
                    "new_job_title": "Sales Specialist (AI & Fabric)",
                    "new_experience_band": "2 yr",
                    "reason": "Exceeded Q1 lead qualification KPI",
                },
            )
            assert hr_promote.status_code == 200
            assert hr_promote.json()["status"] == "promotion"
            assert hr_promote.json()["old_role"] == "fresher"
            assert hr_promote.json()["new_role"] == "specialist"

            # HR CANNOT promote someone to VP or HR, CANNOT self-promote, CANNOT touch VP
            hr_to_vp = await client.post(
                f"/api/v1/auth/users/{emp_id}/role-change",
                headers=hr_headers,
                json={"new_org_role": "vp", "reason": "Illegal escalation"},
            )
            assert hr_to_vp.status_code == 403

            hr_self = await client.post(
                f"/api/v1/auth/users/{hr_id}/role-change",
                headers=hr_headers,
                json={"new_org_role": "vp", "reason": "Self escalation attempt"},
            )
            assert hr_self.status_code == 403

            hr_touch_vp = await client.post(
                f"/api/v1/auth/users/{vp_id}/role-change",
                headers=hr_headers,
                json={"new_org_role": "specialist", "reason": "Cannot demote VP"},
            )
            assert hr_touch_vp.status_code == 403

            # 5. VP logs in, promotes Specialist -> Manager, and demotes back to Lead
            vp_login = await client.post(
                "/api/v1/auth/login",
                json={"identifier": "vp.arjun", "password": "TempVpPassword#2026"},
            )
            assert vp_login.status_code == 200
            vp_headers = {"Authorization": f"Bearer {vp_login.json()['access_token']}"}

            vp_promote = await client.post(
                f"/api/v1/auth/users/{emp_id}/role-change",
                headers=vp_headers,
                json={
                    "new_org_role": "manager",
                    "new_department_code": "SAL",
                    "seat_codes": ["H03"],
                    "reason": "Promoted to Sales Manager by VP",
                },
            )
            assert vp_promote.status_code == 200
            assert vp_promote.json()["status"] == "promotion"
            assert "H03" in vp_promote.json()["employee"]["seats"]

            vp_demote = await client.post(
                f"/api/v1/auth/users/{emp_id}/role-change",
                headers=vp_headers,
                json={
                    "new_org_role": "lead",
                    "new_department_code": "DAT",
                    "seat_codes": [],
                    "reason": "Reassigned to Data Pod Lead",
                },
            )
            assert vp_demote.status_code == 200
            assert vp_demote.json()["status"] == "demotion"
            assert vp_demote.json()["employee"]["department_code"] == "DAT"

            # 6. Admin can promote someone to VP, demote VP -> Manager, and reset temp password
            admin_demote_vp = await client.post(
                f"/api/v1/auth/users/{vp_id}/role-change",
                headers=admin_headers,
                json={"new_org_role": "manager", "reason": "Restructuring executive pod"},
            )
            assert admin_demote_vp.status_code == 200
            assert admin_demote_vp.json()["status"] == "demotion"

            admin_reset_emp = await client.post(
                f"/api/v1/auth/users/{emp_id}/reset-password",
                headers=admin_headers,
                json={"temporary_password": "AdminResetPw#2027", "require_reset_on_login": True},
            )
            assert admin_reset_emp.status_code == 200
            assert admin_reset_emp.json()["must_reset_password"] is True

            # Verify role audit history captured promotions, demotions, and password resets
            hist = await client.get("/api/v1/auth/role-history", headers=admin_headers)
            assert hist.status_code == 200
            actions = {ev["action"] for ev in hist.json()["events"]}
            assert {"employee_created", "user_promotion", "user_demotion", "user_password_reset", "admin_password_reset"}.issubset(actions)
