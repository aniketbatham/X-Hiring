import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import App from "./App";

describe("X Hiring Application", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("renders editorial Overview showcase with Autopilot cards and FAQ", async () => {
    vi.spyOn(globalThis, "fetch")
      .mockResolvedValueOnce(
        new Response(JSON.stringify({ status: "ok", service: "hiretrack-ai", ai_enabled: false }), { status: 200 })
      )
      .mockResolvedValueOnce(
        new Response(JSON.stringify({ items: [], analytics: { total: 0, by_status: {} } }), { status: 200 })
      )
      .mockResolvedValueOnce(new Response(JSON.stringify([]), { status: 200 }))
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({
            splits: [
              {
                split: "overall",
                example_count: 28,
                baseline: { f1: 86.3 },
                context_aware: { f1: 97.64 },
              },
            ],
          }),
          { status: 200 }
        )
      );

    render(<App />);
    expect(
      screen.getByRole("heading", { name: /automate your career search/i })
    ).toBeInTheDocument();
    expect(screen.getByText("01")).toBeInTheDocument();
    expect(screen.getByText("02")).toBeInTheDocument();
    expect(screen.getByText("03")).toBeInTheDocument();
    expect(await screen.findAllByText("97.64%")).not.toHaveLength(0);

    // Flip through the 5-card interactive hero deck
    expect(screen.getByText(/01 \/ 05/i)).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /flip card/i }));
    expect(screen.getByText(/02 \/ 05/i)).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /flip card/i }));
    expect(screen.getByText(/03 \/ 05/i)).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /flip card/i }));
    expect(screen.getByText(/04 \/ 05/i)).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /flip card/i }));
    expect(screen.getByText(/05 \/ 05/i)).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /flip card/i }));
    expect(screen.getByText(/01 \/ 05/i)).toBeInTheDocument();

    // Clicking the top X Hiring brand triggers the 180deg zoom-rotate animation on X
    const brandBtn = screen.getByRole("button", { name: /^x hiring$/i });
    const brandX = brandBtn.querySelector(".brand-x");
    expect(brandX).not.toHaveClass("is-brand-animating");
    fireEvent.click(brandBtn);
    expect(brandBtn.querySelector(".brand-x")).toHaveClass("is-brand-animating");

    // Endless coupled snake-scroll testimonials move both rows in opposite directions
    const topRow = screen.getByTestId("snake-row-top");
    const bottomRow = screen.getByTestId("snake-row-bottom");
    expect(topRow.style.transform).toBe("translate3d(-0px, 0, 0)");
    expect(bottomRow.style.transform).toBe("translate3d(-1140px, 0, 0)");
    fireEvent.click(screen.getByRole("button", { name: /scroll snake forward/i }));
    expect(topRow.style.transform).toBe("translate3d(-260px, 0, 0)");
    expect(bottomRow.style.transform).toBe("translate3d(-880px, 0, 0)");
    fireEvent.click(screen.getByRole("button", { name: /scroll snake backward/i }));
    expect(topRow.style.transform).toBe("translate3d(-0px, 0, 0)");
    expect(bottomRow.style.transform).toBe("translate3d(-1140px, 0, 0)");

    // Individual 3D flippable Insights cards flip independently on click
    const card1 = screen.getByTestId("insights-flip-card-1");
    const card2 = screen.getByTestId("insights-flip-card-2");
    expect(card1).toHaveAttribute("aria-pressed", "false");
    expect(card2).toHaveAttribute("aria-pressed", "false");
    fireEvent.click(card1);
    expect(card1).toHaveAttribute("aria-pressed", "true");
    expect(card2).toHaveAttribute("aria-pressed", "false");
    fireEvent.click(card2);
    expect(card2).toHaveAttribute("aria-pressed", "true");
    expect(screen.getByText(/transparent match scoring/i)).toBeInTheDocument();
    expect(screen.getByText(/end-to-end hiring autopilot/i)).toBeInTheDocument();
  });

  it("validates empty input before calling /api/match", async () => {
    const fetchSpy = vi.spyOn(globalThis, "fetch");
    render(<App initialTab="analyzer" />);

    fireEvent.click(screen.getByRole("button", { name: /^analyze$/i }));
    expect(await screen.findByRole("alert")).toHaveTextContent(/please provide both/i);
    expect(fetchSpy).not.toHaveBeenCalled();
  });

  it("calls /api/match and renders coverage score and skill pills", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValueOnce(
      new Response(
        JSON.stringify({
          score: 60,
          status: "matched",
          mode: "standard",
          matched_skills: ["python", "sql", "excel"],
          missing_skills: ["aws", "docker"],
          required_skills: ["python", "sql", "excel", "aws", "docker"],
          candidate_skills: ["python", "sql", "excel", "tableau"],
          contributions: [],
          explanation: "Matched 3 of 5 recognized required skills (60.0% coverage).",
        }),
        { status: 200, headers: { "Content-Type": "application/json" } }
      )
    );

    render(<App initialTab="analyzer" />);
    fireEvent.click(screen.getByRole("button", { name: /load sample/i }));
    fireEvent.click(screen.getByRole("button", { name: /^analyze$/i }));

    await waitFor(() => {
      expect(screen.getAllByText("60%").length).toBeGreaterThanOrEqual(1);
    });
    expect(screen.getByText(/matched skills \(3\)/i)).toBeInTheDocument();
    expect(screen.getByText(/missing required skills \(2\)/i)).toBeInTheDocument();
  });

  it("handles insufficient_information and API error states cleanly", async () => {
    vi.spyOn(globalThis, "fetch")
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({
            score: null,
            status: "insufficient_information",
            mode: "standard",
            matched_skills: [],
            missing_skills: [],
            required_skills: [],
            candidate_skills: ["python"],
            contributions: [],
            explanation: "No recognized required skills were found.",
          }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        )
      )
      .mockRejectedValueOnce(new Error("Network offline"));

    render(<App initialTab="analyzer" />);
    fireEvent.change(screen.getByLabelText(/resume text/i), {
      target: { value: "Python" },
    });
    fireEvent.change(screen.getByLabelText(/job description/i), {
      target: { value: "Great communication" },
    });

    fireEvent.click(screen.getByRole("button", { name: /^analyze$/i }));
    expect(await screen.findByText(/insufficient information/i)).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /^analyze$/i }));
    expect(await screen.findByRole("alert")).toHaveTextContent(/network offline/i);
  });

  it("navigates to Application Tracker, creates, updates, and deletes applications", async () => {
    const fetchMock = vi
      .spyOn(globalThis, "fetch")
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({
            items: [],
            analytics: {
              total: 0,
              by_status: { Saved: 0, Applied: 0, Interviewing: 0, Offer: 0, Rejected: 0 },
            },
          }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        )
      )
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({
            id: 1,
            company: "DataPulse",
            role: "Analyst Intern",
            status: "Saved",
            match_score: 80,
            notes: "",
            created_at: "2026-12-05T10:00:00Z",
            updated_at: "2026-12-05T10:00:00Z",
          }),
          { status: 201, headers: { "Content-Type": "application/json" } }
        )
      )
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({
            items: [
              {
                id: 1,
                company: "DataPulse",
                role: "Analyst Intern",
                status: "Saved",
                match_score: 80,
                notes: "",
                created_at: "2026-12-05T10:00:00Z",
                updated_at: "2026-12-05T10:00:00Z",
              },
            ],
            analytics: {
              total: 1,
              by_status: { Saved: 1, Applied: 0, Interviewing: 0, Offer: 0, Rejected: 0 },
            },
          }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        )
      );

    render(<App initialTab="analyzer" />);
    fireEvent.click(screen.getByRole("button", { name: /application tracker/i }));
    expect(await screen.findByText(/pipeline analytics/i)).toBeInTheDocument();

    fireEvent.change(screen.getByLabelText(/company/i), {
      target: { value: "DataPulse" },
    });
    fireEvent.change(screen.getByLabelText(/role/i), {
      target: { value: "Analyst Intern" },
    });
    fireEvent.change(screen.getByLabelText(/match score/i), {
      target: { value: "80" },
    });
    fireEvent.click(screen.getByRole("button", { name: /save application/i }));

    expect(await screen.findByText("DataPulse")).toBeInTheDocument();
    expect(fetchMock).toHaveBeenCalledTimes(3);
  });

  it("uploads a resume PDF and populates the editable resume textarea", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValueOnce(
      new Response(
        JSON.stringify({
          filename: "sample_resume.pdf",
          page_count: 1,
          char_count: 35,
          extracted_text: "Skills: Python, SQL, FastAPI, Git",
        }),
        { status: 200, headers: { "Content-Type": "application/json" } }
      )
    );

    render(<App initialTab="analyzer" />);
    const input = screen.getByLabelText(/upload resume pdf/i) as HTMLInputElement;
    const file = new File(["%PDF-1.4 mock"], "sample_resume.pdf", {
      type: "application/pdf",
    });
    fireEvent.change(input, { target: { files: [file] } });

    await waitFor(() => {
      expect(
        (screen.getByLabelText(/resume text/i) as HTMLTextAreaElement).value
      ).toBe("Skills: Python, SQL, FastAPI, Git");
    });
  });

  it("generates career advice and displays offline fallback badge without altering score", async () => {
    vi.spyOn(globalThis, "fetch")
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({
            score: 60,
            status: "matched",
            mode: "standard",
            matched_skills: ["python", "sql", "excel"],
            missing_skills: ["aws", "docker"],
            required_skills: ["python", "sql", "excel", "aws", "docker"],
            candidate_skills: ["python", "sql", "excel", "tableau"],
            contributions: [],
            explanation: "Matched 3 of 5.",
          }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        )
      )
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({
            mode: "offline_fallback",
            model: null,
            summary: "Offline guidance for your goal. Current deterministic coverage is 60%.",
            recommendations: ["Build an AWS + Docker project."],
            priorities: ["Close gap in aws"],
            roadmap: [
              {
                phase: "Weeks 1-2",
                focus: "Core gap: aws",
                actions: ["Deploy a small API container."],
              },
            ],
            disclaimer: "Offline deterministic fallback active.",
          }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        )
      );

    render(<App initialTab="analyzer" />);
    fireEvent.click(screen.getByRole("button", { name: /load sample/i }));
    fireEvent.click(screen.getByRole("button", { name: /^analyze$/i }));
    expect(await screen.findAllByText("60%")).not.toHaveLength(0);

    fireEvent.click(screen.getByRole("button", { name: /generate career advice/i }));
    expect(await screen.findByText(/offline fallback/i)).toBeInTheDocument();
    expect(screen.getAllByText("60%").length).toBeGreaterThanOrEqual(1);
  });

  it("ranks fictional demo opportunities and saves one to tracker", async () => {
    vi.spyOn(globalThis, "fetch")
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({
            mode: "weighted",
            total: 1,
            items: [
              {
                opportunity: {
                  id: "demo-01",
                  is_demo: true,
                  company: "PulseGrid Analytics (Demo)",
                  role: "Junior Data Analyst",
                  requirements: ["python", "sql", "excel"],
                  weights: { python: 5, sql: 3, excel: 2 },
                  experience_level: "Entry Level",
                  location: "Remote",
                  description: "Build KPI dashboards.",
                },
                match: {
                  score: 80,
                  status: "matched",
                  mode: "weighted",
                  matched_skills: ["python", "sql"],
                  missing_skills: ["excel"],
                  required_skills: ["python", "sql", "excel"],
                  candidate_skills: ["python", "sql"],
                  contributions: [
                    { skill: "python", matched: true, weight: 5, contribution: 50 },
                    { skill: "sql", matched: true, weight: 3, contribution: 30 },
                    { skill: "excel", matched: false, weight: 2, contribution: 0 },
                  ],
                  explanation: "Weighted coverage: 80.0%.",
                },
              },
            ],
          }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        )
      )
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({
            id: 10,
            company: "PulseGrid Analytics (Demo)",
            role: "Junior Data Analyst",
            status: "Saved",
            match_score: 80,
            notes: "Demo job",
            created_at: "2026-12-05T10:00:00Z",
            updated_at: "2026-12-05T10:00:00Z",
          }),
          { status: 201, headers: { "Content-Type": "application/json" } }
        )
      );

    render(<App initialTab="analyzer" />);
    fireEvent.click(screen.getByRole("button", { name: /opportunity explorer/i }));
    fireEvent.click(screen.getByRole("button", { name: /rank demo opportunities/i }));

    expect(await screen.findByText("80%")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /save to tracker/i }));
    expect(await screen.findByText(/saved to tracker/i)).toBeInTheDocument();
  });

  it("launches Career Mission Control and handles explicit approval and rejection", async () => {
    vi.spyOn(globalThis, "fetch")
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({
            mission_id: "msn-123",
            objective: "Become an AI Engineer",
            execution_mode: "offline_deterministic",
            model: null,
            profile: { recognized_skills: ["python", "sql"], skill_count: 2 },
            ranked_opportunities: [],
            skill_gaps: ["docker", "llm"],
            roadmap: [
              { phase: "Weeks 1-2", focus: "Docker", actions: ["Build container"] },
            ],
            critic_findings: ["Pending approval required before write."],
            activity: [
              {
                step: 1,
                role: "Profile Analyst",
                tool_name: "analyze_profile",
                status: "ok",
                summary: "Extracted 2 skills.",
                duration_ms: 1.2,
              },
            ],
            pending_actions: [
              {
                action_id: "act-1",
                mission_id: "msn-123",
                tool_name: "save_application",
                company: "VectorForge AI (Demo)",
                role: "AI Engineer Intern",
                match_score: 70,
                notes: "Missing docker",
                status: "pending",
                application_id: null,
              },
            ],
            limits: {
              max_model_calls: 6,
              used_model_calls: 0,
              max_tool_calls: 10,
              used_tool_calls: 4,
              per_tool_cap: 2,
              per_call_timeout_seconds: 10,
              overall_deadline_seconds: 45,
              elapsed_seconds: 0.02,
            },
          }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        )
      )
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({
            action: {
              action_id: "act-1",
              mission_id: "msn-123",
              tool_name: "save_application",
              company: "VectorForge AI (Demo)",
              role: "AI Engineer Intern",
              match_score: 70,
              notes: "Missing docker",
              status: "approved",
              application_id: 1,
            },
            already_processed: false,
            application: null,
          }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        )
      );

    render(<App initialTab="analyzer" />);
    fireEvent.click(screen.getByRole("button", { name: /mission control/i }));
    fireEvent.click(screen.getByRole("button", { name: /launch mission/i }));

    expect(await screen.findByText(/mission msn-123/i)).toBeInTheDocument();
    expect(screen.getByText(/offline deterministic/i)).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /approve & save/i }));
    expect(await screen.findByText(/saved to tracker/i)).toBeInTheDocument();
  });

  it("loads Intelligence Lab metrics and case inspector", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValueOnce(
      new Response(
        JSON.stringify({
          dataset_version: "hiretrack-synth-eval-v1.0",
          total_examples: 28,
          development_count: 14,
          held_out_count: 14,
          splits: [
            {
              split: "overall",
              example_count: 28,
              baseline: {
                method: "keyword_baseline",
                tp: 50,
                fp: 15,
                fn: 2,
                precision: 76.92,
                recall: 96.15,
                f1: 85.47,
              },
              context_aware: {
                method: "context_aware",
                tp: 49,
                fp: 1,
                fn: 3,
                precision: 98.0,
                recall: 94.23,
                f1: 96.08,
              },
            },
          ],
          examples: [
            {
              example_id: "dev-01",
              split: "development",
              category: "negation_and_future_intent",
              text: "Never worked with Python. Professional experience with SQL.",
              expected_skills: ["sql"],
              baseline_predicted: ["python", "sql"],
              context_predicted: ["sql"],
              baseline_fp: ["python"],
              baseline_fn: [],
              context_fp: [],
              context_fn: [],
              evidence: [
                {
                  skill: "python",
                  label: "negated",
                  excerpt: "Never worked with Python",
                  supported: false,
                },
                {
                  skill: "sql",
                  label: "practical_experience",
                  excerpt: "Professional experience with SQL",
                  supported: true,
                },
              ],
              context_is_exact_match: true,
            },
          ],
          failure_cases: [],
          limitations: ["Rule-based clause splitting limitation."],
          proficiency_note: "Evidence only, not proficiency.",
        }),
        { status: 200, headers: { "Content-Type": "application/json" } }
      )
    );

    render(<App initialTab="analyzer" />);
    fireEvent.click(screen.getByRole("button", { name: /intelligence lab/i }));
    expect(await screen.findByText("hiretrack-synth-eval-v1.0")).toBeInTheDocument();
    expect(screen.getByText("96.08%")).toBeInTheDocument();
    expect(screen.getByText(/python \[negated\]/i)).toBeInTheDocument();
  });

  it("runs Smart Copilot profile scan, previews tailored resume, and opens Interview Coach", async () => {
    vi.spyOn(globalThis, "fetch")
      .mockResolvedValueOnce(new Response(JSON.stringify(null), { status: 200 }))
      .mockResolvedValueOnce(new Response(JSON.stringify([]), { status: 200 }))
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({
            full_name: "Aniket Sharma",
            degree: "B.Tech CS",
            graduation_year: "2026",
            recognized_skills: ["python", "sql"],
            projects_summary: "HireTrack AI",
            target_roles: "AI Intern",
            preferred_location: "All",
            min_match_score: 50,
            automation_mode: "review_first",
            updated_at: "2026-12-05T10:00:00Z",
          }),
          { status: 200 }
        )
      )
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({
            new_notifications: 1,
            auto_applied_count: 0,
            unread_count: 1,
            mode: "offline_fallback",
            notifications: [
              {
                id: 1,
                opportunity_id: "sim-1",
                company: "BharatAI Labs",
                role: "AI Intern",
                match_score: 80,
                matched_skills: ["python", "sql"],
                missing_skills: ["docker"],
                tailored_resume_md: "# Aniket Sharma — Tailored Resume Draft",
                message: "New 80% match: AI Intern at BharatAI Labs.",
                status: "unread_pending",
                application_id: null,
                created_at: "2026-12-05T10:00:00Z",
                updated_at: "2026-12-05T10:00:00Z",
              },
            ],
          }),
          { status: 200 }
        )
      );

    render(<App initialTab="analyzer" />);
    fireEvent.click(screen.getByRole("button", { name: /smart copilot/i }));
    fireEvent.click(screen.getByRole("button", { name: /save qualification profile/i }));
    expect(await screen.findByText(/qualification profile saved/i)).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /run opportunity watcher scan/i }));
    expect(await screen.findByText(/new 80% match/i)).toBeInTheDocument();
    expect(screen.getByText(/tailored summary/i)).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /view raw markdown/i }));
    expect(screen.getByText(/aniket sharma — tailored resume draft/i)).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /prepare interview/i }));
    expect(screen.getByRole("heading", { name: /interview & confidence coach/i })).toBeInTheDocument();
  });

  it("generates Interview Coach technical questions and confidence tips", async () => {
    vi.spyOn(globalThis, "fetch")
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({ items: [], analytics: { total: 0, by_status: {} } }),
          { status: 200 }
        )
      )
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({
            company: "VectorForge AI (Demo)",
            role: "AI Engineer Intern",
            mode: "offline_fallback",
            model: null,
            technical_questions: [
              {
                topic: "docker",
                question: "How do you keep Docker images small?",
                why_asked: "Gap check",
                key_points: ["Use slim base image"],
              },
            ],
            knowledge_boosters: [
              {
                concept: "DOCKER Readiness",
                summary: "Understand container layers.",
                quick_example: "Walk through a Dockerfile.",
              },
            ],
            communication_tips: [
              {
                title: "Use STAR for Technical Stories",
                tip: "Keep answers structured under 90 seconds.",
                sample_phrase: "In my project, I built validation...",
              },
            ],
            confidence_checklist: ["Speak slowly and pause."],
            disclaimer: "Offline deterministic interview coach.",
          }),
          { status: 200 }
        )
      );

    render(<App initialTab="analyzer" />);
    fireEvent.click(screen.getByRole("button", { name: /interview coach/i }));
    fireEvent.click(screen.getByRole("button", { name: /generate interview prep/i }));

    expect(await screen.findByText(/how do you keep docker images small\?/i)).toBeInTheDocument();
    expect(screen.getByText(/use star for technical stories/i)).toBeInTheDocument();
  });

  it("supports Full Autopilot auto-apply mode and Interview Coach confidence tracking", async () => {
    vi.spyOn(globalThis, "fetch")
      .mockResolvedValueOnce(new Response(JSON.stringify(null), { status: 200 }))
      .mockResolvedValueOnce(new Response(JSON.stringify([]), { status: 200 }))
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({
            full_name: "Aniket Sharma",
            degree: "B.Tech CS",
            graduation_year: "2026",
            recognized_skills: ["python", "sql"],
            projects_summary: "HireTrack AI",
            target_roles: "AI Intern",
            preferred_location: "All",
            min_match_score: 55,
            automation_mode: "full_autopilot",
            updated_at: "2026-12-05T10:00:00Z",
          }),
          { status: 200 }
        )
      )
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({
            new_notifications: 1,
            auto_applied_count: 1,
            unread_count: 0,
            mode: "offline_fallback",
            notifications: [
              {
                id: 1,
                opportunity_id: "demo-01",
                company: "PulseGrid Analytics (Demo)",
                role: "Junior Data Analyst",
                match_score: 80,
                matched_skills: ["python", "sql"],
                missing_skills: ["tableau"],
                tailored_resume_md: "# Aniket Sharma — Tailored Resume Draft",
                message: "Auto-Applied (80% match): Junior Data Analyst at PulseGrid Analytics (Demo).",
                status: "applied",
                application_id: 1,
                created_at: "2026-12-05T10:00:00Z",
                updated_at: "2026-12-05T10:00:00Z",
              },
            ],
          }),
          { status: 200 }
        )
      );

    render(<App initialTab="analyzer" />);
    fireEvent.click(screen.getByRole("button", { name: /smart copilot/i }));
    fireEvent.change(screen.getByLabelText(/priority \/ dream companies/i), {
      target: { value: "PulseGrid" },
    });
    fireEvent.change(screen.getByLabelText(/job type \/ level/i), {
      target: { value: "Entry Level" },
    });
    fireEvent.click(screen.getByRole("button", { name: "70%+" }));
    fireEvent.click(screen.getByRole("button", { name: /save qualification profile/i }));
    expect(await screen.findByText(/autopilot automatically matched & applied/i)).toBeInTheDocument();
  });

  it("opens company details and interview guide when clicking a company in Application Tracker", async () => {
    vi.spyOn(globalThis, "fetch")
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({
            items: [
              {
                id: 1,
                company: "PulseGrid Analytics (Demo)",
                role: "Junior Data Analyst",
                status: "Applied",
                match_score: 80,
                notes: "Auto-applied by X Hiring Autopilot",
                created_at: "2026-12-05T10:00:00Z",
                updated_at: "2026-12-05T10:00:00Z",
              },
            ],
            analytics: {
              total: 1,
              by_status: { Saved: 0, Applied: 1, Interviewing: 0, Offer: 0, Rejected: 0 },
            },
          }),
          { status: 200 }
        )
      )
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({
            application: {
              id: 1,
              company: "PulseGrid Analytics (Demo)",
              role: "Junior Data Analyst",
              status: "Applied",
              match_score: 80,
              notes: "Auto-applied by X Hiring Autopilot",
              created_at: "2026-12-05T10:00:00Z",
              updated_at: "2026-12-05T10:00:00Z",
            },
            company_overview: "PulseGrid Analytics builds weekly KPI dashboards.",
            hiring_focus: "Evaluates SQL and Python data cleaning.",
            location: "Remote",
            experience_level: "Entry Level",
            matched_skills: ["python", "sql"],
            missing_skills: ["tableau"],
            tailored_resume_md: "# Tailored Resume",
          }),
          { status: 200 }
        )
      )
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({
            company: "PulseGrid Analytics (Demo)",
            role: "Junior Data Analyst",
            company_overview: "PulseGrid Analytics builds weekly KPI dashboards.",
            hiring_focus: "Evaluates SQL and Python data cleaning.",
            mode: "offline_fallback",
            model: null,
            technical_questions: [
              {
                topic: "sql",
                question: "Explain INNER JOIN vs LEFT JOIN.",
                why_asked: "Strength check",
                key_points: ["LEFT JOIN keeps unmatched rows"],
              },
            ],
            knowledge_boosters: [
              {
                concept: "SQL Readiness",
                summary: "Know GROUP BY and HAVING.",
                quick_example: "Cohort query.",
              },
            ],
            communication_tips: [
              {
                title: "Use STAR",
                tip: "Keep answers structured.",
                sample_phrase: "In my project...",
              },
            ],
            confidence_checklist: ["Speak clearly."],
            disclaimer: "Offline coach.",
          }),
          { status: 200 }
        )
      );

    render(<App initialTab="analyzer" />);
    fireEvent.click(screen.getByRole("button", { name: /application tracker/i }));
    const companyBtn = await screen.findByRole("button", {
      name: /pulsegrid analytics \(demo\)/i,
    });
    fireEvent.click(companyBtn);

    expect(await screen.findByText(/pulsegrid analytics builds weekly kpi dashboards/i)).toBeInTheDocument();
    expect(screen.getByText(/explain inner join vs left join/i)).toBeInTheDocument();
  });

  it("supports 1-click Demo Profile sign-in and saving profile preferences", async () => {
    const demoUser = {
      id: 2,
      email: "alex.chen@xhiring.dev",
      full_name: "Alex Chen",
      headline: "CS Senior • AI & Full-Stack",
      degree: "B.S. Computer Science",
      graduation_year: "2026",
      location: "Remote",
      bio: "Building deterministic AI career tools.",
      skills: ["python", "fastapi", "react"],
      target_roles: "AI Engineer Intern",
      projects_summary: "Built X Hiring.",
      min_match_score: 55,
      automation_mode: "review_first",
      portfolio_url: "https://x-hiring.vercel.app",
      github_url: "https://github.com/alexchen",
      linkedin_url: "https://linkedin.com/in/alexchen",
      avatar_color: "#6d28d9",
      created_at: "2026-12-05T10:00:00Z",
      updated_at: "2026-12-05T10:00:00Z",
      stats: {
        applications_count: 2,
        interviewing_count: 1,
        offers_count: 0,
        missions_count: 1,
        unread_notifications: 3,
      },
    };

    vi.spyOn(globalThis, "fetch")
      .mockResolvedValueOnce(
        new Response(JSON.stringify({ token: "tok-demo-123", user: demoUser }), { status: 200 })
      )
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({ ...demoUser, full_name: "Alex Updated" }),
          { status: 200 }
        )
      );

    render(<App initialTab="profile" />);
    fireEvent.click(screen.getByRole("button", { name: /1-click demo profile/i }));

    expect(await screen.findByText("Alex Chen")).toBeInTheDocument();
    expect(screen.getByText(/alex\.chen@xhiring\.dev/i)).toBeInTheDocument();

    const nameInput = screen.getByLabelText(/full name/i);
    fireEvent.change(nameInput, { target: { value: "Alex Updated" } });
    fireEvent.click(screen.getByRole("button", { name: /save profile/i }));

    expect(await screen.findByText(/profile saved and synced/i)).toBeInTheDocument();
  });

  it("opens the floating X Hiring AI Assistant chatbot and sends a quick prompt", async () => {
    window.localStorage.clear();
    vi.spyOn(globalThis, "fetch").mockResolvedValueOnce(
      new Response(
        JSON.stringify({
          reply: "**How X Hiring Calculates Match Scores:**\n- Deterministic backend math in matcher.py.",
          mode: "offline_fallback",
          model: null,
          suggested_tab: "analyzer",
        }),
        { status: 200 }
      )
    );

    render(<App initialTab="analyzer" />);
    fireEvent.click(screen.getByRole("button", { name: /open x hiring actions launcher/i }));
    fireEvent.click(screen.getByRole("button", { name: /chat with x hiring ai/i }));

    expect(screen.getByRole("dialog", { name: /x hiring ai assistant/i })).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /how does x hiring calculate my match score\?/i }));

    expect(await screen.findByText(/deterministic backend math in matcher\.py/i)).toBeInTheDocument();
  });

  it("supports browser popstate back navigation and left-edge touch swipe-back gesture", async () => {
    window.localStorage.clear();
    window.location.hash = "";
    const backSpy = vi.spyOn(window.history, "back").mockImplementation(() => {});
    const { act } = await import("@testing-library/react");

    render(<App initialTab="analyzer" />);

    // Navigate to Interview Coach
    fireEvent.click(screen.getByRole("button", { name: /interview coach/i }));
    expect(window.location.hash).toBe("#coach");

    // Simulate left-edge swipe right on touch device -> triggers history.back()
    const shell = document.querySelector(".saas-shell") as HTMLElement;
    fireEvent.touchStart(shell, { touches: [{ clientX: 18, clientY: 200 }] });
    fireEvent.touchEnd(shell, { changedTouches: [{ clientX: 120, clientY: 205 }] });
    expect(backSpy).toHaveBeenCalledTimes(1);

    // Simulate popstate back to analyzer
    act(() => {
      window.location.hash = "#analyzer";
      window.dispatchEvent(new PopStateEvent("popstate", { state: { tab: "analyzer" } }));
    });
    expect(screen.getByRole("button", { name: /resume analyzer/i })).toHaveAttribute("aria-current", "page");
  });
});
