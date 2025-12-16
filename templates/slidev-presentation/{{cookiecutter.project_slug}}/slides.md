---
# Deck headmatter config (applies to entire presentation)
theme: seriph
title: "{{ cookiecutter.project_name }} — Slidev Presentation-as-Code"
info: |
  A demonstration deck generated from Cookiecutter.
  Built with Slidev (https://sli.dev).
background: https://cover.sli.dev
class: text-center
mdc: true
duration: 30min
---

# Welcome to Slidev

Presentation-as-code for developers

Press Space or Right Arrow for next slide

[GitHub · slidevjs/slidev](https://github.com/slidevjs/slidev)

---

transition: fade-out
layout: center

# What is Slidev?

- 📝 Text-based: author slides in Markdown
- 🎨 Themable: switch themes with a single edit
- 🧑‍💻 Dev-friendly: code highlighting, live coding
- 🤹 Interactive: embed Vue components
- 🎥 Recording: built-in recording and camera view
- 📤 Portable: export to PDF, PPTX, PNGs, SPA
- 🛠 Hackable: bring the whole web platform

Read more: [Why Slidev?](https://sli.dev/guide/why)

---

layout: two-cols
layoutClass: gap-16

# Table of contents

Use the Toc component to generate a table-of-contents.

<Toc minDepth="1" maxDepth="1" />

::right::

- Each section title is clickable
- Titles inferred from slide headings
- Override with `title` and `level` in frontmatter

---

layout: image-right
image: https://cover.sli.dev

# Code

Use code snippets with syntax highlighting.

```ts
// TypeScript example
import { computed, ref } from 'vue'

const count = ref(1)
const doubled = computed(() => count.value * 2)

// Hover types powered by Shiki + Twoslash (when enabled)
console.log(doubled.value)
```

Learn more: https://sli.dev/features/line-highlighting

---

level: 2
class: px-10

# Shiki Magic Move

Powered by shiki-magic-move — animate across multiple code steps.

````md magic-move
```ts {*|2|*}
// step 1
const author = reactive({
  name: 'Ada',
  books: [
    'Vue 2 - Advanced Guide',
    'Vue 3 - Basic Guide',
  ],
})
```

```ts {*|1-2|3-4|3-4,8}
// step 2
export default {
  data() {
    return {
      author: {
        name: 'Ada',
        books: [
          'Vue 2 - Advanced Guide',
          'Vue 3 - Basic Guide',
          'Vue 4 - The Mystery',
        ],
      },
    }
  },
}
```

```ts
// step 3
export default {
  data: () => ({
    author: {
      name: 'Ada',
      books: [
        'Vue 2 - Advanced Guide',
        'Vue 3 - Basic Guide',
        'Vue 4 - The Mystery',
      ],
    },
  }),
}
```
````

---

# Click Animations

You can reveal content by clicks using `v-click`.

- This is always visible
- <span v-click>Shown on first click</span>
- <span v-click>Shown on second click</span>
- <span v-click>Shown on third click</span>

You can also mark inline text with `v-mark`:

<span v-mark.underline.orange>important highlight</span>

More: https://sli.dev/guide/animations#click-animation

---

# Motions

Motion animations powered by @vueuse/motion.

<div
  v-motion
  :initial="{ opacity: 0, x: -80 }"
  :enter="{ opacity: 1, x: 0 }"
  :click-2="{ x: 80 }"
  :leave="{ x: 200 }"
  class="text-3xl font-bold"
>
  Slidev in Motion
</div>

Learn more: https://sli.dev/guide/animations.html#motion

---

# LaTeX

$\LaTeX$ is supported out of the box (via KaTeX).

Inline: $E=mc^2$ and $\int_0^1 x^2\,dx = \tfrac{1}{3}$

Block:

$$
\begin{aligned}
\nabla \cdot \vec{E} &= \frac{\rho}{\varepsilon_0} \\
\nabla \cdot \vec{B} &= 0 \\
\nabla \times \vec{E} &= -\frac{\partial\vec{B}}{\partial t} \\
\nabla \times \vec{B} &= \mu_0\vec{J} + \mu_0\varepsilon_0\frac{\partial\vec{E}}{\partial t}
\end{aligned}
$$

Docs: https://sli.dev/features/latex

---

# Diagrams with Mermaid

Create diagrams from text directly in Markdown.

```mermaid
graph TD
  A[Start] --> B{Choice}
  B -- Yes --> C[Path 1]
  B -- No  --> D[Path 2]
  C --> E[Finish]
  D --> E[Finish]
```

Docs: https://sli.dev/features/mermaid

---

# Diagrams with PlantUML

```plantuml
@startuml
actor User
participant Browser
participant "Slidev App" as App

User -> Browser: Open slides
Browser -> App: load slides.md
App --> Browser: render slides
@enduml
```

Docs: https://sli.dev/features/plantuml

---

# MDC Syntax

Apply classes and components inline for styling and composition.

::div{.p-4 .rounded .bg-teal-100 .text-teal-900}
This block is styled with UnoCSS utility classes via MDC.
::

- Define classes in-line
- Compose components
- Keep content and style close

Docs: https://sli.dev/features/mdc

---

# Importing Slides

You can split the deck into multiple files and import them:

```md
---
src: ./pages/extra-section.md
hide: false
---
```

Docs: https://sli.dev/features/importing-slides

---

layout: two-cols
layoutClass: gap-8

# Live Editor (Monaco)

Turn code blocks into editors or interactive runners.

```ts {monaco}
import { ref } from 'vue'

const n = ref(1)
console.log('n =', n.value)
```

::right::

```ts {monaco-run}
import { version } from 'vue'
console.log('Vue version:', version)
```

Docs: https://sli.dev/custom/config-monaco

---

# Presenter Notes

Add HTML comments at the end of a slide for speaker notes.

<!--
This is a presenter note visible in Presenter Mode.
- Summarize key points
- Remind of the next demo
- Include shortcuts you plan to use
-->

Open Presenter Mode: press `P` during the presentation.

More: https://sli.dev/guide/ui#presenter-mode

---

layout: center
class: text-center

# Theme Switching

Switch themes by changing the headmatter:

```yaml
---
theme: default
---
```

or

```yaml
---
theme: seriph
---
```

Theme gallery: https://sli.dev/resources/theme-gallery

---

layout: two-cols
layoutClass: gap-10

# Keyboard Shortcuts

| Key(s) | Action |
| --- | --- |
| Right / Space | Next animation/slide |
| Left / Shift+Space | Previous animation/slide |
| Up | Previous slide |
| Down | Next slide |

::right::

Try hovering the bottom-left corner to see the navigation controls.

Docs: https://sli.dev/guide/ui#navigation-bar

---

layout: center
class: text-center

# Build and Export

- Dev server: `npm run dev` / `pnpm dev`
- Build SPA: `npm run build`
- Export PDF/PNG/PPTX: `npm run export`

You can host the static build (SPA) on any static hosting provider.

Docs: https://sli.dev/guide/exporting

---

layout: center
class: text-center

# Learn More

- Documentation: https://sli.dev
- GitHub: https://github.com/slidevjs/slidev
- Showcases: https://sli.dev/resources/showcases

Happy presenting!
