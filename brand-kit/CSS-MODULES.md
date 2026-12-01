# Brand styling with CSS Modules

Use this guide with the visual kit when designing or styling either website. Each brand owns its palette and typography. Components use the same named color roles, so a shared component picks up the correct brand from the site layout.

## Brand files

| Brand | Color and typography tokens | Font definitions |
|---|---|---|
| Automex | [Automex tokens](automex/styles/tokens.css) | [Space Grotesk and Inter](automex/styles/fonts.css) |
| Infinity | [Infinity tokens](infinity/styles/tokens.css) | [Space Grotesk, Inter, and Noto Naskh Arabic](infinity/styles/fonts.css) |

The [shared example CSS Module](shared/styles/BrandExamples.module.css) shows headings, body text, primary buttons, text links, panels, form fields, keyboard focus, and logo sizing. Use those rules as a reference for each component's own `.module.css` file. [Astro CSS Modules](https://docs.astro.build/en/guides/imports/#css-modules)

## How to use the colors

| Role | Automex | Infinity |
|---|---|---|
| `--color-brand` and `--color-heading` | Logo navy `#0B2545` | Loop deep blue `#243672` |
| `--color-action` | Logo red `#C9341A` | Action blue `#1E5FA8` |
| `--color-on-action` | White `#FFFFFF` | White `#FFFFFF` |
| `--color-link` and `--color-focus` | Logo navy `#0B2545` | Action blue `#1E5FA8` |
| `--color-graphic` | Logo navy `#0B2545` | Loop blue `#357ABF` |
| `--color-accent` | Logo red `#C9341A` | Loop cyan `#3FBAEB` |
| `--color-text` | Slate `#43576D` | Ink `#101B30` |
| `--color-canvas` and `--color-surface` | White and mist `#F3F6FA` | White and ice `#F0F7FC` |

- **Automex.** Use navy for headings, navigation, and larger color areas. Give red to the primary quote action and small emphasis. Use white or mist for longer text and service content.
- **Infinity.** Use deep blue for headings and navigation, and action blue for interactive elements. Use loop blue and cyan in diagrams and small accents. Use ink text when labeling a cyan surface.
- **Shared components.** Use role variables such as `var(--color-action)` in component styles. Keep the literal palette values in `tokens.css`. Use `--color-border` for decorative dividers and `--color-control-border` when users need to see a field boundary.
- **Home header logos.** Automex renders the bundled horizontal mark in white over its navy hero. Infinity uses its full-color logo over the light header. Elsewhere use the approved logo for the surface and keep the artwork upright in both reading directions.

Use a brand-color text change on hover for navigation and other standalone text links. Mark the current header route with that color and `aria-current="page"`. Keep visible keyboard focus and the resting underline on links embedded in an article.

## Astro setup

1. Use the selected brand's `styles/fonts.css` and `styles/tokens.css` from the brand kit. Infinity imports the English fonts from Automex and defines its local-script font alongside them.
2. Import the brand fonts and tokens in each app's localized route. The shared layout sets `data-brand="automex"` or `data-brand="infinity"` on `html` and supplies the document defaults.
3. Set `lang="en"` and `dir="ltr"` for English. For Infinity, set `lang="prs"` with `dir="rtl"` for Dari and `lang="ps"` with `dir="rtl"` for Pashto. The Infinity tokens select Noto Naskh Arabic, lighter heading weights, and more line height for both local languages.
4. Place each component's CSS Module beside its Astro file. For example, put `ActionLink.astro` beside `ActionLink.module.css` and import the module as `styles`. Use the exported class in markup, such as `class={styles.primaryAction}`.
5. Keep document defaults in [SiteLayout.module.css](../packages/ui/src/site/SiteLayout.module.css). Keep component padding, borders, and responsive rules in the corresponding module. Use logical properties such as `padding-inline`, `margin-block`, and `text-align: start`.

## Reuse shared components

- Start with [SiteLayout](../packages/ui/src/site/SiteLayout.astro) for the page shell, shared header and footer, and document direction. Use [HomePage](../packages/ui/src/home/HomePage.astro) and [its CSS Module](../packages/ui/src/home/HomePage.module.css) as the working references for heading rows, service and work cards, and the quote panel.
- When a Home pattern is reused on another page, extract the shared markup and styles in `packages/ui`. Keep one component for both brands when the behavior is the same. Give callers typed inputs for copy, links, media, and any genuine layout variant.
- Reuse [MediaFigure](../packages/ui/src/media/MediaFigure.astro) for published images and video and [NavigationIcon](../packages/ui/src/navigation/NavigationIcon.astro) for existing directional icons. Keep API calls and locale resolution at the route boundary. Readable names, brand tokens, and a small set of explicit variants keep shared styles easy to change.

## Review before handing off a design

- Check the primary button, text links, field boundaries, and keyboard focus on white and tinted backgrounds.
- Check Infinity in Dari, Pashto, and English. Read the heading and body samples, test long button labels, and inspect contact fields that mix local text with left-to-right email addresses or phone numbers.
- Check the header logo at a typical mobile width, including its contrast and the space around the artwork.

The example module supplies usable style defaults for design exploration. The visual kit remains the reference for colors, typefaces, and logo usage.
