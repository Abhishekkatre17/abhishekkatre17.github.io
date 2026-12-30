# abhishekkatre17.github.io

My portfolio. The whole site is one file, `index.html`, with no build step. GitHub Pages serves it as it is.

## Files

| File | What it is |
|---|---|
| `index.html` | The site |
| `404.html` | Page shown for broken links |
| `og-card.png` | Preview image shown when the link is shared |
| `favicon.svg`, `apple-touch-icon.png`, `icon-192.png`, `icon-512.png`, `site.webmanifest` | Browser and phone icons |
| `Abhishek_Katre_CV.pdf` | General resume (default download) |
| `Abhishek_Katre_CV_Supply_Operations.pdf`, `_Consulting.pdf`, `_Founders_Office.pdf`, `_VC.pdf` | Tailored resumes, served by the "Reading this as" switch |
| `feed.xml`, `sitemap.xml`, `robots.txt` | RSS feed for the writing section, and files for search engines |
| `me.jpg` (optional) | Portrait. When present it appears in About and Contact |

## Links worth sharing

| Link | Opens |
|---|---|
| `https://abhishekkatre17.github.io/` | Everything, default order |
| `?for=ops`, `?for=consulting`, `?for=product`, `?for=founder`, `?for=vc` | Work re-ordered for that reader, with the matching resume |
| `#summary` | The 60-second version |
| `#post-1`, `#post-2`, `#post-3` | One blog post in the reader |
| `#case-request-loss-down-from-33-to-15` | One case, opened (every case has a "Copy a link to this case" button) |

| `#hire` | The hiring desk (fit check, interview answers, quick facts) |
| `#fit-pm`, `#fit-sops`, `#fit-cons`, `#fit-supply`, `#fit-fo`, `#fit-vc` | The hiring desk with that role's fit check already run |
| `#hire-ask`, `#hire-facts` | The interview answers or quick facts tab |

These combine, for example `https://abhishekkatre17.github.io/?for=consulting#summary`.

## Updating

All editable values are in the `PROFILE` block near the top of the main `<script>` in `index.html`: email, LinkedIn, resume file names, photo and the case-study deck link. Medium links go in the `url` field of each post in `POSTS`.

Keyboard: `Ctrl K` (or `⌘K`) or `/` opens search. Printing the page produces a two-page summary.
