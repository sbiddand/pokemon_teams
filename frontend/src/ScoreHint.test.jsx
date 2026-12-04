import { act, fireEvent, render, screen } from "@testing-library/react";
import { expect, it } from "vitest";
import ScoreHint from "./ScoreHint.jsx";

const hint = (
  <ScoreHint score={0.24} label="Squirtle vs Charmander">
    <span>Calculation details</span>
  </ScoreHint>
);

it("opens on hover and stays open while the pointer is over the explanation", () => {
  render(hint);
  const button = screen.getByRole("button");
  fireEvent.mouseEnter(button);
  const tooltip = screen.getByRole("tooltip");
  expect(tooltip).toHaveTextContent("Calculation details");
  expect(button).toHaveAttribute("aria-describedby", tooltip.id);
  fireEvent.mouseLeave(button, { relatedTarget: tooltip });
  expect(screen.getByRole("tooltip")).toBeInTheDocument();
  fireEvent.mouseLeave(tooltip, { relatedTarget: document.body });
  expect(screen.queryByRole("tooltip")).not.toBeInTheDocument();
});

it("supports focus, Escape, tap and outside-tap dismissal", () => {
  render(hint);
  const button = screen.getByRole("button");
  act(() => button.focus());
  expect(screen.getByRole("tooltip")).toBeInTheDocument();
  fireEvent.keyDown(document, { key: "Escape" });
  expect(screen.queryByRole("tooltip")).not.toBeInTheDocument();
  expect(button).toHaveFocus();
  fireEvent.click(button);
  expect(screen.getByRole("tooltip")).toBeInTheDocument();
  fireEvent.pointerDown(document.body);
  expect(screen.queryByRole("tooltip")).not.toBeInTheDocument();
  act(() => button.blur());
  act(() => button.focus());
  expect(screen.getByRole("tooltip")).toBeInTheDocument();
  act(() => button.blur());
  expect(screen.queryByRole("tooltip")).not.toBeInTheDocument();
});
