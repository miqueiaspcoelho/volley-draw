from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.auth import require_auth
from app.db.base import Base
from app.db.session import get_db
from app.main import create_app


@pytest.fixture()
def client() -> Generator[TestClient, None, None]:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    session = TestingSessionLocal()
    app = create_app()

    def override_get_db() -> Generator[Session, None, None]:
        yield session

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[require_auth] = lambda: None
    try:
        yield TestClient(app)
    finally:
        session.close()
        Base.metadata.drop_all(engine)


def test_players_page_renders_form_and_empty_list(client: TestClient) -> None:
    response = client.get("/jogadores")

    assert response.status_code == 200
    assert "Novo jogador" in response.text
    assert 'hx-post="/jogadores"' not in response.text
    assert "Nenhum jogador cadastrado" in response.text


def test_players_page_creates_and_lists_player(client: TestClient) -> None:
    response = client.post(
        "/jogadores",
        data={
            "name": "Miqueias",
            "nickname": "Miq",
            "serving": "5.0",
            "passing": "4.0",
            "setting": "3.0",
            "attacking": "5.0",
            "blocking": "4.0",
            "active": "true",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert "Miqueias" in response.text
    assert "4.2" in response.text


def test_players_page_shows_validation_error(client: TestClient) -> None:
    response = client.post(
        "/jogadores",
        data={
            "name": "Erro",
            "serving": "5.5",
            "passing": "4.0",
            "setting": "3.0",
            "attacking": "5.0",
            "blocking": "4.0",
            "active": "true",
        },
    )

    assert response.status_code == 400
    assert "Confira os campos" in response.text


def test_players_page_edits_and_deactivates_player(client: TestClient) -> None:
    created = client.post(
        "/jogadores",
        data={
            "name": "David",
            "serving": "4.0",
            "passing": "4.0",
            "setting": "3.0",
            "attacking": "4.0",
            "blocking": "5.0",
            "active": "true",
        },
        follow_redirects=True,
    )
    assert created.status_code == 200

    edit_page = client.get("/jogadores/1/editar")
    assert "Editar jogador" in edit_page.text

    updated = client.post(
        "/jogadores/1",
        data={
            "name": "David Lima",
            "serving": "4.0",
            "passing": "4.0",
            "setting": "3.0",
            "attacking": "4.0",
            "blocking": "5.0",
            "active": "true",
        },
        follow_redirects=True,
    )
    assert "David Lima" in updated.text

    redirect = client.post("/jogadores/1/ativo", data={"active": "false"}, follow_redirects=False)
    assert redirect.status_code == 303
    assert redirect.headers["location"] == "/jogadores#player-1"
    inactive = client.get("/jogadores")
    assert 'id="player-1"' in inactive.text
    assert "Inativo" in inactive.text
    activated = client.post("/jogadores/1/ativo", data={"active": "true"}, follow_redirects=False)
    assert activated.headers["location"] == "/jogadores#player-1"
    assert 'data-player-status="active"' in client.get("/jogadores").text


def test_players_page_imports_csv_file(client: TestClient) -> None:
    csv_content = "name,serving,passing,setting,attacking,blocking\nAlexandre,5,5,5,5,3,\nAlice conv Higor ,1,1,1,1,1,\n"

    response = client.post(
        "/jogadores/importar-csv",
        files={"csv_file": ("jogadores.csv", csv_content, "text/csv")},
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert "2 jogador(es) importado(s)." in response.text
    assert "Alexandre" in response.text
    assert "Alice conv Higor" in response.text


def test_player_card_shows_skills_and_search(client: TestClient) -> None:
    client.post(
        "/jogadores",
        data={"name": "João", "nickname": "Joca", "serving": "5.0", "passing": "4.0", "setting": "3.0", "attacking": "2.0", "blocking": "1.0", "active": "true"},
    )
    response = client.get("/jogadores")
    assert 'data-player-search' in response.text
    assert 'data-player-sort' in response.text
    assert 'Maior m\u00e9dia' in response.text
    assert 'Menor m\u00e9dia' in response.text
    assert 'data-player-overall="3.0"' in response.text
    assert 'data-player-name="João Joca"' in response.text
    assert all(label in response.text for label in ("Saque", "Recepção", "Levantamento", "Ataque", "Bloqueio"))
    assert 'href="/jogadores/1/editar#player-form"' in response.text
    assert 'action="/jogadores/1/ativo"' in response.text
    assert '<polygon points=' in response.text
    assert all(f'>{initial}</text>' in response.text for initial in ("S", "R", "L", "A", "B"))
    assert all(f'>{label} ({initial})</dt>' in response.text for label, initial in (("Saque", "S"), ("Recep\u00e7\u00e3o", "R"), ("Levantamento", "L"), ("Ataque", "A"), ("Bloqueio", "B")))


def test_player_panels_open_for_edit_and_validation_error(client: TestClient) -> None:
    from html.parser import HTMLParser

    class PanelParser(HTMLParser):
        def __init__(self) -> None:
            super().__init__()
            self.panels: list[dict] = []

        def handle_starttag(self, tag: str, attrs: list) -> None:
            if tag == "details":
                self.panels.append(dict(attrs))

    def panels(response: object) -> list[dict]:
        parser = PanelParser()
        parser.feed(response.text)
        return parser.panels

    initial = panels(client.get("/jogadores"))
    assert len(initial) == 2
    assert all("open" not in panel for panel in initial)
    invalid = client.post("/jogadores", data={"name": "Teste", "serving": "9"})
    assert "open" in panels(invalid)[1]
    csv_error = client.post("/jogadores/importar-csv", data={})
    assert "open" in panels(csv_error)[0]


def test_player_status_filter_has_both_statuses(client: TestClient) -> None:
    for name, active in (("Ativo", "true"), ("Inativo", "false")):
        client.post("/jogadores", data={"name": name, "serving": "1", "passing": "2", "setting": "3", "attacking": "4", "blocking": "5", "active": active})
    html = client.get("/jogadores").text
    assert 'data-player-status="active"' in html
    assert 'data-player-status="inactive"' in html
    assert 'value="all"' in html
