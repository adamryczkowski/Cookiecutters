import { describe, it, expect, vi } from "vitest";
import { render, screen } from "./test/test-utils";
import userEvent from "@testing-library/user-event";
import CounterButton from "./CounterButton";

describe("CounterButton", () => {
  const defaultProps = {
    label: "Click me",
    count: 0,
    color: "primary" as const,
    size: "medium" as const,
    disabled: false,
    setStateValue: vi.fn(),
  };

  it("renders with label and count", () => {
    render(<CounterButton {...defaultProps} />);

    expect(screen.getByText("Click me")).toBeInTheDocument();
    expect(screen.getByText("0")).toBeInTheDocument();
  });

  it("displays the correct count", () => {
    render(<CounterButton {...defaultProps} count={42} />);

    expect(screen.getByText("42")).toBeInTheDocument();
  });

  it("calls setStateValue when clicked", async () => {
    const setStateValue = vi.fn();
    const user = userEvent.setup();

    render(<CounterButton {...defaultProps} count={5} setStateValue={setStateValue} />);

    await user.click(screen.getByRole("button"));

    expect(setStateValue).toHaveBeenCalledWith("num_clicks", 6);
  });

  it("does not call setStateValue when disabled", async () => {
    const setStateValue = vi.fn();
    const user = userEvent.setup();

    render(<CounterButton {...defaultProps} disabled={true} setStateValue={setStateValue} />);

    await user.click(screen.getByRole("button"));

    expect(setStateValue).not.toHaveBeenCalled();
  });

  it("has correct aria-label", () => {
    render(<CounterButton {...defaultProps} label="Test" count={3} />);

    expect(screen.getByRole("button")).toHaveAttribute("aria-label", "Test, clicked 3 times");
  });

  it("is disabled when disabled prop is true", () => {
    render(<CounterButton {...defaultProps} disabled={true} />);

    expect(screen.getByRole("button")).toBeDisabled();
  });
});
