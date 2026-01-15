import type { ComponentArgs } from "@streamlit/component-v2-lib";

export type CounterButtonStateShape = {
  num_clicks: number;
};

export type CounterButtonDataShape = {
  label: string;
  count: number;
  color: "primary" | "secondary" | "success" | "danger";
  size: "small" | "medium" | "large";
  disabled: boolean;
};

export type CounterButtonProps = Pick<
  ComponentArgs<CounterButtonStateShape, CounterButtonDataShape>,
  "setStateValue"
> &
  CounterButtonDataShape;
