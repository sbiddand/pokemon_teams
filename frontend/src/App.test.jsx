import { fireEvent, render, screen } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import App from "./App.jsx";
import { api } from "./api.js";

vi.mock("./api.js", () => ({ api: vi.fn() }));
vi.mock("./Workspace.jsx", () => ({ default: () => <div>Workspace</div> }));

const ash = { id: "one", username: "ash" };
const unauthorized = () =>
  Object.assign(new Error("Enter a trainer name to continue."), {
    status: 401,
  });

async function enterName(value) {
  fireEvent.change(await screen.findByLabelText("Trainer name"), {
    target: { value },
  });
  fireEvent.click(screen.getByRole("button", { name: "Enter arena" }));
}

it("enters a profile through the API", async () => {
  let signedIn = false;
  api.mockImplementation(async (path) => {
    if (path === "/session") signedIn = true;
    if (signedIn) return ash;
    throw unauthorized();
  });
  render(<App />);
  await enterName("Ash");
  expect(
    await screen.findByRole("button", { name: "Switch trainer · ash" }),
  ).toBeInTheDocument();
  expect(api).toHaveBeenCalledWith("/session", {
    method: "POST",
    body: '{"username":"Ash"}',
  });
});

it("keeps the form and shows failures instead of faking success", async () => {
  api.mockImplementation(async (path) => {
    throw path === "/session" ? new Error("Please retry.") : unauthorized();
  });
  render(<App />);
  await enterName("ash");
  expect(await screen.findByRole("alert")).toHaveTextContent("Please retry.");
  expect(screen.getByLabelText("Trainer name")).toHaveValue("ash");
});

it("reports an outage separately from being signed out", async () => {
  api.mockRejectedValue(Object.assign(new Error("down"), { status: 502 }));
  render(<App />);
  expect(await screen.findByRole("alert")).toHaveTextContent(
    "The arena is unavailable",
  );
});
