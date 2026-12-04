import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import AlertBanner from "./AlertBanner.jsx";
import { useApi } from "./useApi.js";
import { api } from "./api.js";

vi.mock("./api.js", () => ({ api: vi.fn() }));
const empty = {
  teams: [],
  latest_event_id: 0,
  pokemon_count: 0,
  detected_at: null,
};
const summary = {
  latest_event_id: 42,
  pokemon_count: 1,
  detected_at: "2026-12-03T19:04:00Z",
  teams: [
    {
      id: "a",
      name: "Team A",
      pokemon: [
        {
          id: 25,
          name: "pikachu",
          changes: [
            {
              field: "stats.speed",
              old: 80,
              new: 90,
              detected_at: "2026-12-03T19:00:00Z",
            },
            {
              field: "types",
              old: ["electric"],
              new: ["electric", "flying"],
              detected_at: "2026-12-03T19:04:00Z",
            },
          ],
        },
      ],
    },
  ],
};
function Harness() {
  const request = useApi("/alerts");
  return <AlertBanner request={request} onSessionExpired={vi.fn()} />;
}

it("labels type-chart changes with attack direction and multipliers", async () => {
  const changed = structuredClone(summary);
  changed.teams[0].pokemon[0].changes = [
    {
      field: "type_chart.fire.water",
      old: 0.5,
      new: 2,
      detected_at: summary.detected_at,
    },
  ];
  api.mockResolvedValue(changed);
  render(<Harness />);
  expect(
    await screen.findByText("Fire → Water effectiveness 0.5× → 2×"),
  ).toBeInTheDocument();
});

it("shows one summary, the local detection time and expandable changes", async () => {
  api.mockResolvedValue(summary);
  render(<Harness />);
  expect(
    await screen.findByRole("heading", {
      name: "1 Pokémon on Team A has updates",
    }),
  ).toBeInTheDocument();
  const dateLine = screen.getByText(/Found in our PokéAPI check on/);
  expect(dateLine.querySelector("time")).toHaveAttribute(
    "dateTime",
    summary.detected_at,
  );
  expect(dateLine).toHaveTextContent(
    new Date(summary.detected_at).toLocaleString(undefined, {
      month: "short",
      day: "numeric",
      hour: "numeric",
      minute: "2-digit",
    }),
  );
  const details = screen
    .getByText("Team A", { selector: "summary" })
    .closest("details");
  expect(details).not.toHaveAttribute("open");
  fireEvent.click(details.querySelector("summary"));
  expect(details).toHaveAttribute("open");
  expect(screen.getByText("Speed 80 → 90")).toBeVisible();
  expect(screen.getByText("Types Electric → Electric/Flying")).toBeVisible();
});

it("distinguishes repeated identical changes using each event's local date and time", async () => {
  const repeated = structuredClone(summary);
  const timestamps = ["2026-12-03T19:58:19Z", "2026-12-03T20:18:02Z"];
  repeated.detected_at = timestamps[1];
  repeated.teams[0].pokemon[0].changes = timestamps.map((detected_at) => ({
    field: "stats.attack",
    old: 40,
    new: 48,
    detected_at,
  }));
  api.mockResolvedValue(repeated);
  render(<Harness />);
  const rows = await screen.findAllByText("Attack 40 → 48");
  expect(rows).toHaveLength(2);
  const dates = rows.map((row) => row.closest("li").querySelector("time"));
  timestamps.forEach((timestamp, index) => {
    expect(dates[index]).toHaveAttribute("dateTime", timestamp);
    expect(dates[index]).toHaveTextContent(
      new Date(timestamp).toLocaleString(undefined, {
        month: "short",
        day: "numeric",
        hour: "numeric",
        minute: "2-digit",
        second: "2-digit",
        timeZoneName: "short",
      }),
    );
  });
  expect(dates[0].textContent).not.toBe(dates[1].textContent);
});

it("shortens a long list of team names and uses the distinct Pokémon count", async () => {
  api.mockResolvedValue({
    ...summary,
    pokemon_count: 6,
    teams: ["A", "B", "C", "D"].map((name) => ({
      ...summary.teams[0],
      id: name,
      name: `Team ${name}`,
    })),
  });
  render(<Harness />);
  expect(
    await screen.findByRole("heading", {
      name: "6 Pokémon on Team A, Team B and 2 more have updates",
    }),
  ).toBeInTheDocument();
});

it("dismisses only the displayed ID and stays hidden after remounting", async () => {
  let server = summary;
  api.mockImplementation(async (path, options) => {
    if (path === "/alerts/dismiss") {
      server = empty;
      return null;
    }
    return server;
  });
  const view = render(<Harness />);
  fireEvent.click(
    await screen.findByRole("button", { name: "Dismiss updates" }),
  );
  await waitFor(() =>
    expect(screen.queryByRole("region")).not.toBeInTheDocument(),
  );
  expect(api).toHaveBeenCalledWith("/alerts/dismiss", {
    method: "PUT",
    body: '{"through":42}',
  });
  view.unmount();
  render(<Harness />);
  await waitFor(() =>
    expect(api.mock.calls.filter(([path]) => path === "/alerts")).toHaveLength(
      3,
    ),
  );
  expect(screen.queryByRole("region")).not.toBeInTheDocument();
});

it("shows a newer event returned after dismissing the previously displayed summary", async () => {
  let server = summary;
  api.mockImplementation(async (path) => {
    if (path === "/alerts/dismiss") {
      server = { ...summary, latest_event_id: 43 };
      return null;
    }
    return server;
  });
  render(<Harness />);
  fireEvent.click(
    await screen.findByRole("button", { name: "Dismiss updates" }),
  );
  await waitFor(() =>
    expect(
      screen.getByRole("button", { name: "Dismiss updates" }),
    ).toBeEnabled(),
  );
  expect(screen.getByRole("region")).toBeInTheDocument();
  expect(api).toHaveBeenCalledWith("/alerts/dismiss", {
    method: "PUT",
    body: '{"through":42}',
  });
});

it("renders no banner for an empty response", async () => {
  api.mockResolvedValue(empty);
  render(<Harness />);
  await waitFor(() => expect(api).toHaveBeenCalled());
  expect(screen.queryByRole("region")).not.toBeInTheDocument();
});

it("shows a load error and retries through useApi", async () => {
  api
    .mockRejectedValueOnce(new Error("Server unavailable"))
    .mockResolvedValue(summary);
  render(<Harness />);
  fireEvent.click(await screen.findByRole("button", { name: "Retry updates" }));
  expect(await screen.findByRole("region")).toBeInTheDocument();
  expect(screen.queryByRole("alert")).not.toBeInTheDocument();
});

it("preserves the summary after a failed dismissal and allows retry", async () => {
  let failed = false;
  api.mockImplementation(async (path) => {
    if (path === "/alerts/dismiss") {
      failed = true;
      throw new Error("Try again");
    }
    return summary;
  });
  render(<Harness />);
  fireEvent.click(
    await screen.findByRole("button", { name: "Dismiss updates" }),
  );
  expect(await screen.findByRole("alert")).toHaveTextContent(
    "Could not dismiss updates",
  );
  expect(failed).toBe(true);
  expect(screen.getByRole("region")).toBeInTheDocument();
  expect(screen.getByRole("button", { name: "Retry dismissal" })).toBeEnabled();
});
