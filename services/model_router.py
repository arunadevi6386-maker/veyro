"""Central, configuration-driven provider/model routing for Veyro.

This module contains model identifiers and selection policy only.  Network
requests remain in provider adapters so neither Flask routes nor the browser
need to know credentials, payload formats, or provider-specific model names.
"""

from __future__ import annotations

import os
import time
from dataclasses import dataclass

from services.nvidia_models import (
    REGISTERED,
    nvidia_lightning_model_id,
    nvidia_model_for_key,
)



TEXT_FAST = "text_fast"
TEXT_GENERAL = "text_general"
TEXT_REASONING = "text_reasoning"
VISION = "vision"
IMAGE_GENERATION = "image_generation"
VIDEO_GENERATION = "video_generation"
VIDEO_WITH_VOICE = "video_with_voice"
VIDEO_UNDERSTANDING = "video_understanding"
EMBEDDING = "embedding"
TRANSLATION = "translation"
ASR = "asr"
DOCUMENT_PARSE = "document_parse"


RESPONSE_MODE_FAST = "fast"
RESPONSE_MODE_NORMAL = "normal"
RESPONSE_MODE_SMART = "smart"
RESPONSE_MODES = frozenset({
    RESPONSE_MODE_FAST,
    RESPONSE_MODE_NORMAL,
    RESPONSE_MODE_SMART,
})


def normalize_response_mode(value):
    """Return a safe user-facing policy name; unknown values use Normal."""
    candidate = str(value or "").strip().lower()
    return candidate if candidate in RESPONSE_MODES else RESPONSE_MODE_NORMAL


def text_request_class_for_mode(value):
    """Map the validated response policy onto the existing text router."""
    return {
        RESPONSE_MODE_FAST: TEXT_FAST,
        RESPONSE_MODE_NORMAL: TEXT_GENERAL,
        RESPONSE_MODE_SMART: TEXT_REASONING,
    }[normalize_response_mode(value)]


@dataclass(frozen=True)
class ModelCandidate:
    provider: str
    model: str
    task: str
    tier: str
    cost_class: str
    configured: bool
    available: bool
    enabled_for_routing: bool = False


class ProviderCooldown:
    """Small process-local backoff for repeated transient upstream failures."""

    def __init__(self, threshold=2, cooldown_seconds=30, clock=time.monotonic):
        self.threshold = max(1, int(threshold))
        self.cooldown_seconds = max(1, int(cooldown_seconds))
        self.clock = clock
        self._failures = {}
        self._cooldowns = {}

    def is_available(self, provider, model):
        return self._cooldowns.get((provider, model), 0) <= self.clock()

    def record_success(self, provider, model):
        key = (provider, model)
        self._failures.pop(key, None)
        self._cooldowns.pop(key, None)

    def record_transient_failure(self, provider, model):
        key = (provider, model)
        count = self._failures.get(key, 0) + 1
        self._failures[key] = count
        if count >= self.threshold:
            self._cooldowns[key] = self.clock() + self.cooldown_seconds


def _enabled(value):
    return bool(value and str(value).strip())


class VeyroModelRouter:
    """Returns ordered, safe-to-inspect candidate metadata for each task."""

    def __init__(self, env=None, cooldown=None):
        self.env = os.environ if env is None else env
        self.cooldown = cooldown or ProviderCooldown(
            self.env.get("VEYRO_PROVIDER_FAILURE_THRESHOLD", 2),
            self.env.get("VEYRO_PROVIDER_COOLDOWN_SECONDS", 30),
        )

    def provider_configured(self, provider):
        if provider == "gemini":
            return _enabled(self.env.get("GEMINI_API_KEY"))
        if provider == "cloudflare":
            return _enabled(self.env.get("CLOUDFLARE_ACCOUNT_ID")) and _enabled(
                self.env.get("CLOUDFLARE_AI_TOKEN") or self.env.get("CLOUDFLARE_API_TOKEN")
            )
        if provider == "bluesminds":
            return _enabled(self.env.get("BLUESMINDS_API_KEY"))
        if provider == "bytez":
            return _enabled(self.env.get("BYTEZ_API_KEY"))
        if provider == "openrouter":
            return _enabled(self.env.get("OPENROUTER_API_KEY"))
        if provider == "nvidia":
            return _enabled(self.env.get("NVIDIA_API_KEY"))
        return False

    def provider_routing_enabled(self, provider):
        """Configuration readiness, distinct from credentials being present."""
        if provider == "cloudflare":
            return str(self.env.get("CLOUDFLARE_AI_ROUTING_ENABLED", "")).strip().lower() in {"1", "true", "yes", "on"}
        if provider == "bluesminds":
            return str(self.env.get("BLUESMINDS_ROUTING_ENABLED", "")).strip().lower() in {"1", "true", "yes", "on"}
        if provider == "bytez":
            # Discovery credentials are not authorization to route user media.
            # No Bytez model has passed readiness verification.
            return False
        return self.provider_configured(provider)

    def _candidate(self, provider, model, task, tier, cost_class, available=True):
        configured = self.provider_configured(provider)
        enabled_for_routing = self.provider_routing_enabled(provider)
        return ModelCandidate(
            provider, model, task, tier, cost_class, configured,
            configured and enabled_for_routing and available,
            enabled_for_routing,
        )

    def _nvidia_lightning_candidate(self, task):
        model = nvidia_lightning_model_id(self.env)
        return self._candidate(
            "nvidia", model, task, "verified_optional", "paid_or_unknown", bool(model),
        )

    def _nvidia_registered_candidate(self, key, task, tier="experimental"):
        definition = nvidia_model_for_key(key)
        model = definition.hosted_model_id if definition else ""
        return self._candidate(
            "nvidia", model or "", task, tier, "trial_or_unknown",
            bool(model and definition.availability == REGISTERED),
        )

    def _with_nvidia_lightning(self, task, existing_candidates):
        """Optionally put verified Lightning first for an explicit local canary.

        Normal deployments preserve the existing candidate order. The canary
        flag does not bypass model readiness, provider routing, or explicit
        user-routing enablement; ``route`` still applies all of those gates.
        """
        lightning = self._nvidia_lightning_candidate(task)
        canary = str(
            self.env.get("NVIDIA_LIGHTNING_LOCAL_CANARY_PRIORITY", "")
        ).strip().lower() in {"1", "true", "yes", "on"}
        return (lightning, *existing_candidates) if canary else (*existing_candidates, lightning)

    def candidates(self, task):
        # Cloudflare credentials do not establish live health. Until an
        # operator explicitly enables routing, existing verified providers stay
        # first and Cloudflare candidates remain registered but unavailable.
        if task == TEXT_FAST:
            return self._with_nvidia_lightning(task, (
                self._candidate(
                    "gemini",
                    self.env.get(
                        "VEYRO_FAST_GEMINI_MODEL",
                        "gemini-flash-lite-latest",
                    ).strip(),
                    task,
                    "verified_primary",
                    "paid_or_unknown",
                ),
                self._candidate(
                    "openrouter",
                    self.env.get("VEYRO_FAST_OPENROUTER_MODEL", "openrouter/free").strip(),
                    task,
                    "fast_primary",
                    "free_allocation",
                ),
                self._candidate(
                    "openrouter",
                    self.env.get(
                        "VEYRO_FAST_OPENROUTER_FALLBACK_MODEL",
                        "dots-studio/dots-3-note-preview:free",
                    ).strip(),
                    task,
                    "fast_fallback",
                    "free_allocation",
                ),
                self._candidate("bluesminds", "deepseek-v3", task, "secondary", "limited_free_credit"),
                self._candidate("cloudflare", self.env.get("VEYRO_FAST_CHAT_MODEL", "@cf/zai-org/glm-4.7-flash"), task, "experimental", "free_allocation"),
                self._candidate("cloudflare", "@cf/google/gemma-4-26b-a4b-it", task, "experimental", "free_allocation"),
            ))
        if task == TEXT_GENERAL:
            return self._with_nvidia_lightning(task, (
                self._candidate(self.env.get("TEXT_PRIMARY_PROVIDER", "openrouter").strip().lower(), self.env.get("TEXT_MODEL", "openrouter/free").strip(), task, "existing_primary", "paid_or_unknown"),
                self._candidate("bluesminds", "z-ai/glm-5.1", task, "secondary", "limited_free_credit"),
                self._candidate("bluesminds", "deepseek-v3", task, "fallback", "limited_free_credit"),
                self._candidate("cloudflare", self.env.get("VEYRO_GENERAL_CHAT_MODEL", "@cf/google/gemma-4-26b-a4b-it"), task, "experimental", "free_allocation"),
                self._candidate("cloudflare", "@cf/zai-org/glm-4.7-flash", task, "experimental", "free_allocation"),
            ))
        if task == TEXT_REASONING:
            return self._with_nvidia_lightning(task, (
                self._candidate(self.env.get("TEXT_PRIMARY_PROVIDER", "openrouter").strip().lower(), self.env.get("TEXT_MODEL", "openrouter/free").strip(), task, "existing_primary", "paid_or_unknown"),
                self._candidate("bluesminds", "z-ai/glm-5.1", task, "secondary", "limited_free_credit"),
                self._candidate("bluesminds", "deepseek-r1", task, "fallback", "limited_free_credit"),
                self._candidate("cloudflare", self.env.get("VEYRO_REASONING_MODEL", "@cf/nvidia/nemotron-3-120b-a12b"), task, "experimental", "free_allocation"),
                self._candidate("cloudflare", "@cf/google/gemma-4-26b-a4b-it", task, "experimental", "free_allocation"),
                self._nvidia_registered_candidate("nvidia_nemotron_3_ultra", task, "deep_reasoning"),
                self._nvidia_registered_candidate("nvidia_deepseek_v4_pro", task, "deep_reasoning"),
            ))
        if task == VISION:
            license_accepted = str(self.env.get("CLOUDFLARE_LLAMA_VISION_LICENSE_ACCEPTED", "")).lower() in {"1", "true", "yes"}
            return (
                self._candidate(
                    "openrouter",
                    self.env.get(
                        "VEYRO_VISION_OPENROUTER_MODEL",
                        "dots-studio/dots-3-note-preview:free",
                    ).strip(),
                    task,
                    "verified_primary",
                    "free_allocation",
                ),
                self._candidate(self.env.get("VISION_PRIMARY_PROVIDER", "nvidia").strip().lower(), self.env.get("VISION_PRIMARY_MODEL", "meta/llama-3.2-90b-vision-instruct").strip(), task, "existing_primary", "paid_or_unknown"),
                self._candidate("cloudflare", self.env.get("VEYRO_VISION_MODEL", "@cf/google/gemma-4-26b-a4b-it"), task, "experimental", "free_allocation"),
                self._candidate("cloudflare", "@cf/meta/llama-3.2-11b-vision-instruct", task, "experimental", "free_allocation", license_accepted),
                self._nvidia_registered_candidate("nvidia_kimi_k3", task, "multimodal"),
                self._nvidia_registered_candidate("nvidia_muse_glimmer", task, "multimodal"),
            )
        if task == IMAGE_GENERATION:
            return (
                self._candidate("cloudflare", self.env.get("IMAGE_GENERATION_MODEL", "@cf/black-forest-labs/flux-1-schnell"), task, "fast", "free_allocation"),
                self._candidate("cloudflare", "@cf/leonardo/phoenix-1.0", task, "quality", "free_allocation"),
                self._candidate("cloudflare", "@cf/leonardo/lucid-origin", task, "quality_fallback", "free_allocation"),
            )
        if task in {VIDEO_GENERATION, VIDEO_WITH_VOICE}:
            provider = self.env.get("VIDEO_GENERATION_PROVIDER", "disabled").strip().lower()
            model = self.env.get("VIDEO_GENERATION_MODEL", "").strip()
            if provider == "bytez":
                existing = (self._candidate("bytez", model, task, "optional", "paid_or_unknown", bool(model)),)
            else:
                existing = ()
            if task == VIDEO_GENERATION:
                return (*existing, self._nvidia_registered_candidate("nvidia_cosmos3_nano", task))
            return existing
        if task == VIDEO_UNDERSTANDING:
            return (self._nvidia_registered_candidate("nvidia_cosmos3_nano_reasoner", task),)
        if task == EMBEDDING:
            return (self._nvidia_registered_candidate("nvidia_nemotron_embed", task),)
        if task == TRANSLATION:
            return (self._nvidia_registered_candidate("nvidia_riva_translate", task),)
        if task == DOCUMENT_PARSE:
            return (self._nvidia_registered_candidate("nvidia_nemotron_parse", task),)
        if task == ASR:
            return (self._nvidia_registered_candidate("nvidia_canary_1b_asr", task),)
        return ()

    def route(self, task):
        from services.model_readiness import model_for, model_is_user_eligible
        from services.operational_metrics import latency_stage
        safe_candidates = []
        with latency_stage("routing"):
            for candidate in self.candidates(task):
                if not candidate.available or not self.cooldown.is_available(candidate.provider, candidate.model):
                    continue
                if model_for(candidate.provider, candidate.model) is not None:
                    try:
                        with latency_stage("readiness"):
                            eligible = model_is_user_eligible(
                                candidate.provider, candidate.model, env=self.env, task=task,
                                cooldown=self.cooldown,
                            )
                        if not eligible:
                            continue
                    except Exception:
                        # An unavailable readiness store must never expose a new
                        # provider, but must not interrupt a known legacy route.
                        continue
                safe_candidates.append(candidate)
        return tuple(safe_candidates)

    def catalog(self):
        """Safe internal metadata; no account identifiers or credentials."""
        return [candidate.__dict__.copy() for task in (TEXT_FAST, TEXT_GENERAL, TEXT_REASONING, VISION, IMAGE_GENERATION, VIDEO_UNDERSTANDING, VIDEO_GENERATION, VIDEO_WITH_VOICE, EMBEDDING, TRANSLATION, ASR, DOCUMENT_PARSE) for candidate in self.candidates(task)]
