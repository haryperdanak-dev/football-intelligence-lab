# Football Intelligence Lab V2: React foundation

This is an **isolated frontend prototype**. The existing Streamlit application at repository root remains unchanged.

## Local development

Requires Node.js 20.19+ or 22.12+.

```bash
cd frontend
npm install
npm run dev
```

Open the localhost URL shown by Vite. Production check: `npm run build`.

## Cloudflare Pages deployment

1. Create a Cloudflare Pages project connected to `haryperdanak-dev/football-intelligence-lab`.
2. Select branch `feature/react-v2-foundation` for preview, or deploy the branch manually via a separate preview project. **Do not replace the Streamlit production app.**
3. Set root directory to `frontend`, build command to `npm run build`, output directory to `dist` (relative to root).
4. Deploy. Pages provides a `pages.dev` URL. A custom domain is optional.

## Data & methodology

The app requests public StatsBomb Open Data JSON at runtime. It shows the official match score and computes event-based shots, xG, passes, and pass completion. It does **not** use simulated match statistics or infer tracking-based movement. The shot map uses raw StatsBomb event locations and does not claim normalized attack direction. Loading large event files may be slow and GitHub raw rate/access restrictions may apply. For scale, replace runtime raw JSON fetches with a licensed precomputed dataset pipeline.

This is a first design foundation, not a finished analytics platform. Match Insights is a deterministic, evidence-based text summary, not an LLM. The Tactical and Predictive navigation items are explicitly disabled until implemented. No club trademarks or logos are embedded.

**Attribution:** StatsBomb Open Data. Review [license and attribution conditions](https://<scrubbed-url-domain>/statsbomb/open-data) before public deployment; official StatsBomb logo requirements may apply.
