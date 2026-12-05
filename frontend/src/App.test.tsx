import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import App from "./App";

describe("Resume Analyzer (M2)", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("validates empty input before calling /api/match", async () => {
    const fetchSpy = vi.spyOn(globalThis, "fetch");
    render(<App />);

    fireEvent.click(screen.getByRole("button", { name: /analyze/i }));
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

    render(<App />);
    fireEvent.click(screen.getByRole("button", { name: /load sample/i }));
    fireEvent.click(screen.getByRole("button", { name: /analyze/i }));

    await waitFor(() => {
      expect(screen.getByText("60%")).toBeInTheDocument();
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

    render(<App />);
    fireEvent.change(screen.getByLabelText(/resume text/i), {
      target: { value: "Python" },
    });
    fireEvent.change(screen.getByLabelText(/job description/i), {
      target: { value: "Great communication" },
    });

    fireEvent.click(screen.getByRole("button", { name: /analyze/i }));
    expect(await screen.findByText(/insufficient information/i)).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /analyze/i }));
    expect(await screen.findByRole("alert")).toHaveTextContent(/network offline/i);
  });
});
