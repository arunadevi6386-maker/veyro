"""Readiness-gating coverage for the disposable NVIDIA local canary."""

import os
import uuid

import pytest

import database as database_module
from database import create_user, delete_user, get_user_by_email
from services.admin_repository import update_ai_model_readiness
from services.model_router import TEXT_GENERAL, VeyroModelRouter
from services.nvidia_models import NVIDIA_NEMOTRON_35_LIGHTNING_MODEL_ID
from tests._database_isolation import (
    activate_test_database,
    seed_nvidia_lightning_canary_readiness,
)


LIGHTNING_KEY = "nvidia_nemotron_35_lightning"
UNREGISTERED_NVIDIA_KEY = "nvidia_unverified_model"


@pytest.fixture
def canary_actor():
    activate_test_database()
    connection = database_module.connect_db()
    try:
        connection.execute(
            "DELETE FROM ai_model_readiness WHERE model_key IN (?, ?)",
            (LIGHTNING_KEY, UNREGISTERED_NVIDIA_KEY),
        )
        connection.commit()
    finally:
        connection.close()

    email = f"canary-readiness-{uuid.uuid4().hex}@example.invalid"
    create_user("canary-readiness", email, "test-password")
    actor = get_user_by_email(email)
    yield actor

    connection = database_module.connect_db()
    try:
        connection.execute(
            "DELETE FROM ai_model_readiness WHERE model_key IN (?, ?)",
            (LIGHTNING_KEY, UNREGISTERED_NVIDIA_KEY),
        )
        connection.commit()
    finally:
        connection.close()
    delete_user(actor["id"])


def _env(**overrides):
    values = {
        "NVIDIA_API_KEY": "test-nvidia-key",
        "NVIDIA_ROUTING_ENABLED": "true",
        "NVIDIA_LIGHTNING_LOCAL_CANARY_PRIORITY": "true",
        "OPENROUTER_API_KEY": "test-openrouter-key",
    }
    values.update(overrides)
    return values


def _first_route(env):
    return VeyroModelRouter(env).route(TEXT_GENERAL)[0]


def test_canary_priority_does_not_bypass_missing_lightning_readiness(canary_actor):
    first = _first_route(_env())
    assert first.provider == "openrouter"
    assert first.model == "openrouter/free"


def test_seeded_lightning_is_first_only_when_all_nvidia_gates_are_enabled(canary_actor):
    status = seed_nvidia_lightning_canary_readiness(canary_actor["id"], _env())
    assert status["live_verified"] is True
    assert status["health_state"] == "HEALTHY"
    assert status["user_routing_enabled"] is True
    assert status["user_eligible"] is True

    first = _first_route(_env())
    assert (first.provider, first.model) == ("nvidia", NVIDIA_NEMOTRON_35_LIGHTNING_MODEL_ID)


@pytest.mark.parametrize(
    "env",
    (
        _env(NVIDIA_API_KEY=""),
        _env(NVIDIA_ROUTING_ENABLED="false"),
    ),
)
def test_seeded_readiness_does_not_bypass_nvidia_credential_or_routing_gate(canary_actor, env):
    seed_nvidia_lightning_canary_readiness(canary_actor["id"], _env())
    first = _first_route(env)
    assert first.provider == "openrouter"


def test_seed_does_not_enable_any_other_nvidia_shortlist_model(canary_actor):
    seed_nvidia_lightning_canary_readiness(canary_actor["id"], _env())
    route = VeyroModelRouter(_env()).route(TEXT_GENERAL)
    nvidia_models = [candidate.model for candidate in route if candidate.provider == "nvidia"]
    assert nvidia_models == [NVIDIA_NEMOTRON_35_LIGHTNING_MODEL_ID]


def test_unverified_nvidia_model_cannot_be_enabled_by_the_lightning_seed(canary_actor):
    seed_nvidia_lightning_canary_readiness(canary_actor["id"], _env())
    update_ai_model_readiness(UNREGISTERED_NVIDIA_KEY, health_state="HEALTHY", live_verified=True)
    route = VeyroModelRouter(_env()).route(TEXT_GENERAL)
    assert all(candidate.model == NVIDIA_NEMOTRON_35_LIGHTNING_MODEL_ID for candidate in route if candidate.provider == "nvidia")


def test_seed_refuses_to_operate_when_database_is_not_the_active_disposable_path(canary_actor):
    original_database = database_module.DATABASE
    try:
        database_module.DATABASE = os.path.join(os.getcwd(), "chat_history.db")
        with pytest.raises(RuntimeError, match="active disposable SQLite database"):
            seed_nvidia_lightning_canary_readiness(canary_actor["id"], _env())
    finally:
        database_module.DATABASE = original_database
