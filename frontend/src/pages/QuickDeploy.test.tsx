import "@testing-library/jest-dom/vitest";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";

import { QuickDeploy } from "@/pages/QuickDeploy";
import { ServerContext } from "@/hooks/useServer";

vi.mock("@/lib/api", () => ({
  api: {
    getConnectedExchanges: vi.fn().mockResolvedValue(["binance_perpetual"]),
    getAvailableConfigs: vi.fn().mockResolvedValue({
      configs: [],
      controller_types: { market_making: ["pmm_dynamic"] },
    }),
    qdSnapshot: vi.fn().mockResolvedValue(null),
    qdSuggest: vi.fn().mockResolvedValue({ suggestions: [], params: {}, reasoning: "" }),
    qdDeploy: vi.fn().mockResolvedValue({}),
  },
}));

function renderPage() {
  const qc = new QueryClient();
  return render(
    <QueryClientProvider client={qc}>
      <ServerContext value={{ server: "main", setServer: vi.fn() }}>
        <MemoryRouter>
          <QuickDeploy />
        </MemoryRouter>
      </ServerContext>
    </QueryClientProvider>,
  );
}

describe("QuickDeploy page", () => {
  it("renders both tab buttons", () => {
    renderPage();
    expect(screen.getByText("Market-first")).toBeInTheDocument();
    expect(screen.getByText("Controller-first")).toBeInTheDocument();
  });

  it("switches tabs when clicked", async () => {
    renderPage();
    const user = userEvent.setup();
    await user.click(screen.getByText("Controller-first"));
    await waitFor(() => {
      expect(screen.getByPlaceholderText(/Search controllers/i)).toBeInTheDocument();
    });
  });

  it("prompts to select a server when none active", () => {
    const qc = new QueryClient();
    render(
      <QueryClientProvider client={qc}>
        <ServerContext value={{ server: null, setServer: vi.fn() }}>
          <MemoryRouter>
            <QuickDeploy />
          </MemoryRouter>
        </ServerContext>
      </QueryClientProvider>,
    );
    expect(screen.getByText("Select a server")).toBeInTheDocument();
  });
});
