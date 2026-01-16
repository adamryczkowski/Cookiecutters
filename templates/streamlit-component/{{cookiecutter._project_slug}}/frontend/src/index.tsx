import type { Component, ComponentArgs } from "@streamlit/component-v2-lib";
import { StrictMode } from "react";
import { createRoot, Root } from "react-dom/client";
import createCache, { EmotionCache } from "@emotion/cache";
import { CacheProvider } from "@emotion/react";

import CounterButton from "./CounterButton";
import type { CounterButtonDataShape, CounterButtonStateShape } from "./types";

const reactRoots: WeakMap<ComponentArgs["parentElement"], Root> = new WeakMap();
const emotionCaches: WeakMap<ComponentArgs["parentElement"], EmotionCache> =
  new WeakMap();

/**
 * Gets or creates an Emotion cache for the given parent element.
 * The cache is configured to inject styles into the Shadow DOM
 * instead of the document head, which is necessary for Streamlit V2 components
 * that render inside Shadow DOM for style isolation.
 */
function getOrCreateEmotionCache(
  parentElement: ComponentArgs["parentElement"],
): EmotionCache {
  let cache = emotionCaches.get(parentElement);
  if (!cache) {
    // Get the shadow root from the parent element
    const shadowRoot = parentElement.getRootNode() as ShadowRoot;

    // Create a style container element inside the shadow root
    // This is where Emotion will inject its style tags
    let styleContainer = shadowRoot.querySelector(
      ".emotion-style-container",
    ) as HTMLElement | null;
    if (!styleContainer) {
      styleContainer = document.createElement("div");
      styleContainer.className = "emotion-style-container";
      // Insert at the beginning of the shadow root
      shadowRoot.insertBefore(styleContainer, shadowRoot.firstChild);
    }

    cache = createCache({
      key: "streamlit-component",
      container: styleContainer,
      prepend: true,
    });
    emotionCaches.set(parentElement, cache);
  }
  return cache;
}

const CounterButtonRoot: Component<
  CounterButtonStateShape,
  CounterButtonDataShape
> = (args) => {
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

  // Get or create the Emotion cache for this component instance
  const emotionCache = getOrCreateEmotionCache(parentElement);

  reactRoot.render(
    <StrictMode>
      <CacheProvider value={emotionCache}>
        <CounterButton
          label={label}
          count={count}
          color={color}
          size={size}
          disabled={disabled}
          setStateValue={setStateValue}
        />
      </CacheProvider>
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
