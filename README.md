# Automation Excellence

Automation Excellence powers two company websites from one publishing system. Visitors can explore services such as web and app development, automation, and digital marketing, browse project examples, and request a quote. Staff use one dashboard to manage content and inquiries for both brands.

| Website | Who it serves | Languages |
| --- | --- | --- |
| [Automex](https://automex.tech/) | Businesses worldwide | English |
| [Infinity](https://infinity-solutions.pro/) | Businesses and organizations in Afghanistan | Dari, Pashto, and English |

## How it works

Staff can save and preview drafts in Wagtail. Publishing makes content available on the selected site without a code release. Each quote goes to the inbox for the brand that received it. Infinity supports right-to-left layouts in Dari and Pashto.

```mermaid
flowchart TD
    Visitors["Website visitors"] --> Automex["Automex website"]
    Visitors --> Infinity["Infinity website"]
    Automex -->|Loads pages and sends quotes| Backend["Shared Django backend and Wagtail dashboard"]
    Infinity -->|Loads pages and sends quotes| Backend
    Staff["Content and inquiry staff"] --> Backend
    Backend --> Database[("PostgreSQL database")]
```

## What we built it with

| Technology | What it does |
| --- | --- |
| **Astro, TypeScript, and Node.js** | Build and serve the two public websites. |
| **Python, Django, and Wagtail** | Manage content, staff access, and quote requests. |
| **PostgreSQL** | Stores content records, translations, and inquiries. |

## How we develop it

Each website has its own branding and can be released independently. Shared components keep common features such as navigation and quote forms consistent. Changes to shared code are checked on both sites.

```mermaid
flowchart LR
    Change["Make a change"] --> Preview["Run and preview locally"]
    Preview --> Check["Run checks and review"]
    Check --> Release["Release the affected site or backend"]
```

## Where to start

- [Frontend guide](frontends/README.md) covers both website apps, shared components, and local previews.
- [Backend guide](backend/README.md) covers the database, Wagtail dashboard, and tests.

To run the project locally, follow the backend setup first, then start either website using the frontend guide.
