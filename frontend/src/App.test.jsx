import { render, screen, fireEvent } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import App from "./App.jsx";
import { api } from "./api.js";

vi.mock("./api.js", () => ({ api: vi.fn() }));
vi.mock("./Workspace.jsx", () => ({ default: () => <div>Workspace</div> }));

describe("trainer entry", () => {
  it("enters a profile through the API", async () => {
    api.mockRejectedValueOnce(Object.assign(new Error(), { status: 401 }));
    api.mockResolvedValueOnce({ id: "one", username: "ash" });
    render(<App />);
    fireEvent.change(await screen.findByLabelText("Trainer name"), {
      target: { value: "Ash" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Enter arena" }));
    expect(
      await screen.findByRole("button", { name: "Switch trainer · ash" }),
    ).toBeInTheDocument();
    expect(api).toHaveBeenCalledWith("/session", {
      method: "POST",
      body: '{"username":"Ash"}',
    });
  });

  it("keeps the form and shows failures instead of faking success", async () => {
    api.mockRejectedValueOnce(Object.assign(new Error(), { status: 401 }));
    api.mockRejectedValueOnce(new Error("Please retry."));
    render(<App />);
    fireEvent.change(await screen.findByLabelText("Trainer name"), {
      target: { value: "ash" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Enter arena" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("Please retry.");
    expect(screen.getByLabelText("Trainer name")).toHaveValue("ash");
  });
});
