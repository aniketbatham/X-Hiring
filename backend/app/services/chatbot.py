"""X Hiring AI Assistant chatbot service with Gemini integration and deterministic offline fallback."""

from __future__ import annotations

from typing import Any, Callable

from pydantic import BaseModel, Field

from app.config import Settings, get_settings
from app.schemas import ChatRequest, ChatResponse, UserProfileResponse
from app.services.gemini_client import call_structured_interaction


class _StructuredChatReply(BaseModel):
    reply: str = Field(..., min_length=1)
    suggested_tab: str | None = None


def _build_offline_reply(
    req: ChatRequest,
    user_profile: UserProfileResponse | None = None,
) -> ChatResponse:
    """Provide helpful, deterministic guidance tailored to X Hiring and the user's profile."""
    text = req.message.lower()
    profile_hint = ""
    if user_profile is not None:
        skills_preview = ", ".join(user_profile.skills[:5]) if user_profile.skills else "no skills saved yet"
        profile_hint = (
            f"\n\n**Your Profile Context ({user_profile.full_name}):** "
            f"Skills: {skills_preview} · Tracked applications: {user_profile.stats.applications_count}."
        )

    if any(k in text for k in ("score", "match", "calculate", "weight", "coverage", "ats")):
        return ChatResponse(
            reply=(
                "**How X Hiring Calculates Match Scores:**\n"
                "- **Deterministic Formula:** Every score is computed transparently in the backend (`matcher.py`) — AI never invents or overrides percentages.\n"
                "- **Standard Coverage:** `(Matched Required Skills / Total Required Skills) × 100`.\n"
                "- **Weighted Coverage:** Assigns custom weights (for example `python:5, sql:3, excel:2`) so high-priority skills count more.\n"
                "- Open **Resume Analyzer** to upload a PDF or paste your resume & job description."
                + profile_hint
            ),
            mode="offline_fallback",
            model=None,
            suggested_tab="analyzer",
        )

    if any(k in text for k in ("copilot", "auto-apply", "autopilot", "tailor", "resume draft")):
        return ChatResponse(
            reply=(
                "**How Smart Copilot Works:**\n"
                "- Save your qualification profile once (or sync it from **Profile**).\n"
                "- Run **Opportunity Watcher Scan** to match your skills against opportunities above your minimum match threshold.\n"
                "- **Review First** drafts a tailored Markdown resume and waits for your **Apply** click; **Full Autopilot** auto-tailors and logs applications to **Application Tracker**."
                + profile_hint
            ),
            mode="offline_fallback",
            model=None,
            suggested_tab="copilot",
        )

    if any(k in text for k in ("interview", "coach", "prepare", "question", "star", "confidence")):
        return ChatResponse(
            reply=(
                "**Preparing with Interview Coach:**\n"
                "- Enter your target company, role, matched strengths, and missing skill gaps.\n"
                "- Get **technical questions** with key talking points, **knowledge boosters** for gap areas, and **communication tips** (STAR structure & pacing).\n"
                "- Draft your spoken outline in the practice box and check off the **Confidence Checklist**."
                + profile_hint
            ),
            mode="offline_fallback",
            model=None,
            suggested_tab="coach",
        )

    if any(k in text for k in ("rank", "opportunity", "explorer", "job", "role", "filter")):
        return ChatResponse(
            reply=(
                "**Ranking Roles in Opportunity Explorer:**\n"
                "- Paste your resume or load your profile skills, choose **Standard** or **Weighted** ranking, and filter by location or level.\n"
                "- Roles are sorted deterministically by match score, matched-skill count, and title.\n"
                "- Click **Save to Tracker** on any role to track it in **Application Tracker**."
                + profile_hint
            ),
            mode="offline_fallback",
            model=None,
            suggested_tab="explorer",
        )

    if any(k in text for k in ("mission", "agent", "roadmap", "5-role", "multi")):
        return ChatResponse(
            reply=(
                "**Career Mission Control:**\n"
                "- Runs a bounded 5-role pipeline (**Profile Analyst → Opportunity Scout → Skill Gap Strategist → Tracker Coordinator → Critic Reviewer**).\n"
                "- Stages recommended roles for your explicit **Approve** or **Reject** confirmation before saving to your tracker."
                + profile_hint
            ),
            mode="offline_fallback",
            model=None,
            suggested_tab="mission",
        )

    if any(k in text for k in ("profile", "account", "sign", "login", "save")):
        return ChatResponse(
            reply=(
                "**Your X Hiring Profile System:**\n"
                "- Sign in, create an account, or use **1-Click Demo Profile** in the **Profile** tab.\n"
                "- Your applications, missions, and Smart Copilot notifications are isolated to your account.\n"
                "- Saving your profile automatically syncs your skills and preferences with **Smart Copilot**."
                + profile_hint
            ),
            mode="offline_fallback",
            model=None,
            suggested_tab="profile",
        )

    return ChatResponse(
        reply=(
            "I am the **X Hiring AI Assistant**. I can help you navigate the platform or plan your next step:\n"
            "- **Resume Analyzer:** Upload a PDF or test deterministic standard/weighted ATS skill coverage.\n"
            "- **Smart Copilot:** Auto-match opportunities and generate tailored resume drafts.\n"
            "- **Interview Coach:** Practice company-specific technical & behavioral questions.\n"
            "- **Opportunity Explorer & Tracker:** Rank roles and manage your application pipeline."
            + profile_hint
        ),
        mode="offline_fallback",
        model=None,
        suggested_tab=req.context_tab,
    )


def generate_chat_reply(
    req: ChatRequest,
    user_profile: UserProfileResponse | None = None,
    settings: Settings | None = None,
    client_factory: Callable[[str, int], Any] | None = None,
) -> ChatResponse:
    """Generate an AI assistant reply using google-genai with bounded retry and offline fallback."""
    cfg = settings or get_settings()
    if not cfg.ai_enabled or (not cfg.gemini_api_key and not cfg.openrouter_api_key):
        return _build_offline_reply(req, user_profile=user_profile)

    history_lines = "\n".join(
        f"{msg.role.upper()}: {msg.content}" for msg in req.history[-8:]
    )
    profile_summary = (
        f"Signed-in user: {user_profile.full_name} ({user_profile.headline}), "
        f"skills={user_profile.skills[:15]}, target_roles={user_profile.target_roles}, "
        f"applications={user_profile.stats.applications_count}."
        if user_profile is not None
        else "User is browsing in guest mode."
    )
    system_instruction = (
        "You are the X Hiring AI Assistant — concise, encouraging, and accurate. "
        "X Hiring tabs: overview, analyzer (Resume Analyzer), copilot (Smart Copilot), "
        "coach (Interview Coach), explorer (Opportunity Explorer), mission (Mission Control), "
        "lab (Intelligence Lab), tracker (Application Tracker), profile (Profile). "
        "Never invent or override numeric match scores."
    )
    prompt = (
        f"Active tab: {req.context_tab or 'overview'}\n"
        f"{profile_summary}\n"
        f"Recent conversation:\n{history_lines or '(none)'}\n\n"
        f"User question: {req.message}\n"
        "Return concise markdown (bold + bullet points) in `reply` and optional `suggested_tab`."
    )

    parsed, _used_calls, _failure_reason = call_structured_interaction(
        prompt=prompt,
        system_instruction=system_instruction,
        schema_cls=_StructuredChatReply,
        settings=cfg,
        client_factory=client_factory,
    )
    if parsed is not None:
        return ChatResponse(
            reply=parsed.reply,
            mode="gemini",
            model=cfg.openrouter_model if cfg.openrouter_api_key else cfg.gemini_model,
            suggested_tab=parsed.suggested_tab,
        )
    return _build_offline_reply(req, user_profile=user_profile)
