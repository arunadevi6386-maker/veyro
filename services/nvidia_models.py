"""Verified NVIDIA Build catalog metadata and capability boundaries.

This is intentionally a *registry*, not a list of implicit routes. A hosted
model is never exposed to a Veyro user merely because NVIDIA documents it.
Readiness is evaluated for the requested capability by ``model_readiness``.
"""

from __future__ import annotations

import os
from dataclasses import dataclass


REGISTERED = "REGISTERED"
LOCAL_API_UNAVAILABLE = "LOCAL_API_UNAVAILABLE"
NVIDIA_NEMOTRON_35_LIGHTNING_MODEL_ID = "nvidia/nemotron-3.5-lightning-30b-a3b"
NVIDIA_NEMOTRON_35_LIGHTNING_THINK_LIVE_VERIFIED = True


@dataclass(frozen=True)
class NvidiaModelDefinition:
    key: str
    display_name: str
    hosted_model_id: str | None
    capabilities: tuple[str, ...]
    endpoint_type: str
    protocol: str
    free_endpoint_available: bool
    download_available: bool
    timeout_profile: str
    availability: str = REGISTERED
    notes: str = ""


# IDs and endpoint families come from NVIDIA's current Build/API references.
# LOCAL_API_UNAVAILABLE is used when the public catalog lacks a sufficiently
# precise hosted request contract for Veyro.
NVIDIA_TARGET_MODELS = (
    NvidiaModelDefinition("nvidia_nemotron_35_lightning", "Nemotron 3.5 Lightning 30B-A3B", NVIDIA_NEMOTRON_35_LIGHTNING_MODEL_ID, ("text", "chat", "reasoning"), "chat_completions", "openai_compatible", True, True, "text"),
    NvidiaModelDefinition("nvidia_deepseek_v4_pro", "DeepSeek V4 Pro 0813", "deepseek-ai/deepseek-v4-pro-0813", ("text", "reasoning", "coding"), "chat_completions", "openai_compatible", True, True, "reasoning"),
    NvidiaModelDefinition("nvidia_nemotron_3_ultra", "Nemotron 3 Ultra 550B-A55B", "nvidia/nemotron-3-ultra-550b-a55b", ("text", "reasoning", "coding"), "chat_completions", "openai_compatible", True, True, "reasoning"),
    NvidiaModelDefinition("nvidia_kimi_k3", "Kimi K3", "moonshotai/kimi-k3", ("vision", "multimodal", "reasoning", "coding"), "chat_completions", "openai_compatible", True, True, "vision"),
    NvidiaModelDefinition("nvidia_muse_glimmer", "Muse Glimmer 30B", "meta/muse-glimmer-30b", ("vision", "multimodal", "reasoning", "coding"), "chat_completions", "openai_compatible", True, True, "vision"),
    NvidiaModelDefinition("nvidia_cosmos3_nano_reasoner", "Cosmos3 Nano Reasoner", "nvidia/cosmos3-nano-reasoner", ("video_understanding", "vision"), "openai_reasoner", "openai_compatible", True, True, "video", notes="Hosted request reference is not sufficiently specific for Veyro video uploads."),
    NvidiaModelDefinition("nvidia_cosmos3_nano", "Cosmos3 Nano", "nvidia/cosmos3-nano", ("video_generation",), "generation", "custom_rest", True, True, "generation", notes="Documented model card describes b64_video but not a public endpoint URL."),
    NvidiaModelDefinition("nvidia_flux_2_klein", "FLUX.2 Klein 4B", "black-forest-labs/flux.2-klein-4b", ("image_generation",), "image_generation", "custom_rest", True, False, "generation", notes="Preview API currently limits image editing to predefined example images."),
    NvidiaModelDefinition("nvidia_nemotron_embed", "Nemotron 3 Embed 1B", "nvidia/nemotron-3-embed-1b", ("embedding",), "embeddings", "openai_compatible", True, True, "embedding"),
    NvidiaModelDefinition("nvidia_riva_translate", "Riva Translate 4B Instruct V2", "nvidia/riva-translate-4b-instruct-v2", ("translation",), "chat_completions", "openai_compatible", True, True, "translation"),
    NvidiaModelDefinition("nvidia_nemotron_parse", "Nemotron Parse", "nvidia/nemotron-parse", ("document_parse", "ocr"), "chat_completions", "openai_compatible", True, True, "vision"),
    NvidiaModelDefinition("nvidia_canary_1b_asr", "Canary 1B ASR", None, ("asr",), "unknown", "unknown", False, True, "audio", LOCAL_API_UNAVAILABLE, "No current NVIDIA hosted API reference was found for a safe Veyro ASR request."),
)

MODELS_BY_KEY = {item.key: item for item in NVIDIA_TARGET_MODELS}


def nvidia_lightning_model_id(env=None):
    """Return only the approved Lightning ID; reject unverified overrides."""
    source = os.environ if env is None else env
    configured = str(source.get("NVIDIA_NEMOTRON_35_LIGHTNING_MODEL") or "").strip()
    if configured and configured != NVIDIA_NEMOTRON_35_LIGHTNING_MODEL_ID:
        return ""
    return NVIDIA_NEMOTRON_35_LIGHTNING_MODEL_ID


def nvidia_lightning_think_live_verified():
    return NVIDIA_NEMOTRON_35_LIGHTNING_THINK_LIVE_VERIFIED


def nvidia_model_for_key(key):
    return MODELS_BY_KEY.get(key)


def nvidia_live_verified_capabilities(key):
    """Capabilities independently verified in Veyro, never inferred by model."""
    if key == "nvidia_nemotron_35_lightning":
        return frozenset({"text", "reasoning"})
    return frozenset()


def nvidia_model_catalog(env=None):
    """Return safe catalog metadata only; never disclose configured values."""
    source = os.environ if env is None else env
    catalog = []
    for definition in NVIDIA_TARGET_MODELS:
        model_id = nvidia_lightning_model_id(source) if definition.key == "nvidia_nemotron_35_lightning" else definition.hosted_model_id
        verified = nvidia_live_verified_capabilities(definition.key)
        catalog.append({
            "key": definition.key, "provider": "nvidia", "display_name": definition.display_name,
            "hosted_model_id": definition.hosted_model_id, "model_id_configured": bool(model_id),
            "capabilities": list(definition.capabilities), "endpoint_type": definition.endpoint_type,
            "protocol": definition.protocol, "free_endpoint_available": definition.free_endpoint_available,
            "download_available": definition.download_available, "timeout_profile": definition.timeout_profile,
            "readiness": definition.availability, "live_verified": False,
            "live_verified_capabilities": sorted(verified), "user_routing_enabled_capabilities": [],
            "text_live_verified": "text" in verified, "reasoning_live_verified": "reasoning" in verified,
            "user_routing_eligible": False, "notes": definition.notes,
        })
    return catalog
