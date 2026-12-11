import io
import os
import unittest
from datetime import date
from unittest.mock import patch

os.environ["DATABASE_URL"] = "sqlite:///:memory:"
os.environ["JWT_SECRET_KEY"] = "test-only-secret"
from app import app
from extensions import db


class MainFlowTest(unittest.TestCase):
    def setUp(self):
        app.config["TESTING"] = True
        self.context = app.app_context()
        self.context.push()
        db.create_all()
        self.client = app.test_client()
        self.client.post("/register", json={"email": "teste@example.com", "password": "Senha123"})
        response = self.client.post("/login", json={"email": "teste@example.com", "password": "Senha123"})
        self.headers = {"Authorization": "Bearer " + response.json["access_token"]}

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.context.pop()

    def test_upload_dashboard_category_goal_and_report(self):
        today = date.today().strftime("%d/%m/%Y")
        csv = f"Data;Descricao;Valor\n{today};COBRANCA XYZ;100,00\n{today};SERVICO XYZ;-25,00\n".encode()
        response = self.client.post(
            "/upload",
            headers=self.headers,
            data={"extratos[]": (io.BytesIO(csv), "extrato.csv")},
            content_type="multipart/form-data",
        )
        self.assertEqual(response.status_code, 200, response.json)
        self.assertIn("2 novas transações", response.json["msg"])

        response = self.client.post("/api/metas", headers=self.headers, json={
            "period": "this_month", "metas": {"entradasOperacionais": 150}})
        self.assertEqual(response.status_code, 200, response.json)

        response = self.client.get("/api/dashboard-data?period=this_month", headers=self.headers)
        self.assertEqual(response.status_code, 200, response.json)
        self.assertEqual(response.json["kpis"]["lucroLiquido"]["current"], 75)
        self.assertEqual(response.json["kpis"]["entradasOperacionais"]["target"], 150)
        self.assertEqual(len(response.json["rawTransactions"]), 2)
        self.assertEqual(len(response.json["transacoesNaoCategorizadas"]), 1)
        pending = response.json["transacoesNaoCategorizadas"][0]
        chosen_category = "entradasOperacionais" if pending["valor"] > 0 else "custosFixos"

        response = self.client.get("/api/dashboard-data?period=last_month", headers=self.headers)
        self.assertEqual(response.status_code, 200, response.json)
        self.assertEqual(response.json["rawTransactions"], [])

        response = self.client.post("/api/bulk-save-rules", headers=self.headers, json={
            "rules": [{"entidade": pending["entidade"], "categoria": chosen_category}]})
        self.assertEqual(response.status_code, 200, response.json)
        response = self.client.get("/api/dashboard-data?period=this_month", headers=self.headers)
        self.assertGreaterEqual(response.json["kpis"][chosen_category]["current"], abs(pending["valor"]))
        self.assertEqual(len(response.json["transacoesNaoCategorizadas"]), 0)

        with patch("app.gerar_sumario_ia", return_value="Relatório de teste"):
            response = self.client.post("/api/generate-report", headers=self.headers, json={"period": "this_month"})
        self.assertEqual(response.status_code, 200, response.json)
        self.assertEqual(response.json["report_text"], "Relatório de teste")

    def test_import_report_and_validation(self):
        today = date.today().strftime("%d/%m/%Y")
        csv = f"Data;Descrição;Valor\n{today};Recebimento café;100,00\ninvalida;Teste;30,00\n".encode("utf-8")
        def upload():
            return self.client.post("/upload", headers=self.headers, data={
                "extratos[]": (io.BytesIO(csv), "extrato.csv")
            }, content_type="multipart/form-data")
        response = upload()
        self.assertEqual(response.status_code, 200, response.json)
        self.assertTrue(any("2 linhas lidas; 1 válidas; 1 descartadas" in item for item in response.json["avisos"]))
        self.assertEqual(response.json["descartadas_duplicadas"], 0)
        response = upload()
        self.assertEqual(response.status_code, 200, response.json)
        self.assertEqual(response.json["descartadas_duplicadas"], 1)
        response = self.client.post("/upload", headers=self.headers, data={
            "extratos[]": (io.BytesIO(b"texto"), "../arquivo.pdf")
        }, content_type="multipart/form-data")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(self.client.get("/fix-db-migration").status_code, 404)
    def test_account_statements_and_estimated_balance(self):
        accounts = []
        for name in ("Conta A", "Conta B"):
            response = self.client.post("/api/accounts", headers=self.headers, json={"name": name})
            self.assertEqual(response.status_code, 201, response.json)
            accounts.append(response.json["id"])
        today = date.today()
        csv = f"Data;Descricao;Valor\n{today.strftime('%d/%m/%Y')};Compra repetida;-10,00\n{today.strftime('%d/%m/%Y')};Compra repetida;-10,00\n".encode()
        def upload(account_id, payload=csv):
            return self.client.post("/upload", headers=self.headers, data={
                "account_id": str(account_id),
                "opening_date": today.isoformat(),
                "opening_balance": "100.00",
                "extratos[]": (io.BytesIO(payload), "extrato.csv")
            }, content_type="multipart/form-data")
        first = upload(accounts[0])
        self.assertEqual(first.status_code, 200, first.json)
        self.assertIn("2 novas transações", first.json["msg"])
        self.assertEqual(upload(accounts[0]).status_code, 409)
        other = upload(accounts[1])
        self.assertEqual(other.status_code, 200, other.json)
        self.assertIn("2 novas transações", other.json["msg"])
        balance = self.client.get(f"/api/accounts/{accounts[0]}/balance", headers=self.headers)
        self.assertEqual(balance.status_code, 200)
        self.assertEqual(balance.json["estimated_balance"], 80)
        self.assertEqual(balance.json["transaction_count"], 2)
        self.assertEqual(self.client.get("/api/accounts/999/balance", headers=self.headers).status_code, 404)
    def test_report_requires_transactions(self):
        response = self.client.post("/api/generate-report", headers=self.headers, json={"period": "this_month"})
        self.assertEqual(response.status_code, 400, response.json)


if __name__ == "__main__":
    unittest.main()
