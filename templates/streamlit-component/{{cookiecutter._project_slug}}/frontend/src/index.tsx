import type { Component, ComponentArgs } from "@streamlit/component-v2-lib";
import { StrictMode } from "react";
import { createRoot, Root } from "react-dom/client";

import CounterButton from "./CounterButton";
import type { CounterButtonDataShape, CounterButtonStateShape } from "./types";

const reactRoots: WeakMap<ComponentArgs["parentElement"], Root> = new WeakMap();

const CounterButtonRoot: Component<CounterButtonStateShape, CounterButtonDataShape> = (args) => {
  const { data, parentElement, setStateValue } = args;

  const rootElement = parentElement.querySelector(".react-root");

  if (!rootElement) {
    throw new Error("React root element not found");
  }

  let reactRoot = reactRoots.get(parentElement);
  if (!reactRoot) {
    reactRoot = createRoot(rootElement);
    reactRoots.set(parentElement, reactRoot);
  }

  const { label, count, color, size, disabled } = data;

  reactRoot.render(
    <StrictMode>
      <CounterButton
        label={label}
        count={count}
        color={color}
        size={size}
        disabled={disabled}
        setStateValue={setStateValue}
      />
    </StrictMode>,
  );

  return () => {
    const root = reactRoots.get(parentElement);
    if (root) {
      root.unmount();
      reactRoots.delete(parentElement);
    }
  };
};

export default CounterButtonRoot;
