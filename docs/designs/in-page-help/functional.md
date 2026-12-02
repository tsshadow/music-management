# In-Page Help — Functional Design

## Overview

Every page gets a help button. A tap opens a panel with the manual for that page: what the page is
for, how its search works, and what each button does. The page stays open under the panel, so the
search text, the filters and the scroll position are still there when the panel closes.

The manual under Settings > Help stays the index. It explains the app as a whole. The new panel
explains one page. Both use the same text, in Dutch and in English.

The first pages to get their own article are Beheer > Labels, Beheer > Genre curatie and the
Beheer > Bronnen pages. Every other page opens the nearest article that exists: a listener page
opens its section of the manual, a Beheer page opens a short article about Beheer.

## User Stories

- As a new curator, I want to open help on Beheer > Labels, so that I learn how the search works
  and what happens when I open a label.
- As a listener, I want a help button on the page I am on, so that I do not have to find the
  manual in Settings first.
- As a desktop user, I want F1 or `?` to open the help for the page, so that I do not need the
  mouse.
- As a curator, I want a small `?` next to a search box, so that I go straight to the part of the
  article that explains that search.
- As a phone user, I want the Back gesture to close the help panel, so that Back does not take me
  off the page I was reading about.
- As the owner, I want to send someone a link that opens a page with its help panel open, so that
  I can answer a question with a link.

## Functional Flows

### Open and close

| Situation | Observable outcome |
|---|---|
| The user taps the `?` button in the top bar. | The help panel opens with the article for that page. On a desktop it opens at the right side, next to the page. On a phone it fills the screen. |
| The user presses F1 anywhere in the app. | Same as the button. The browser does not open its own help. |
| The user presses `?` while no text field has focus. | Same as the button. |
| The user presses `?` in a search box or another text field. | The `?` is typed. The panel does not open. |
| The user taps a small `?` next to a search box or a filter. | The panel opens at the section of the article about that control. |
| The panel is open and the user presses Escape, taps the close button, or uses Back. | The panel closes. The page under it is the same as before: same search, same filters, same scroll position. |
| The panel is open and the user taps a link in the article to another page. | The app goes to that page and the panel closes. |
| The user is in car mode. | There is no help button. F1 and `?` do nothing. |
| A dialog is open. | F1 and `?` do nothing until the dialog closes. |

### Which article opens

| Situation | Observable outcome |
|---|---|
| The page has its own article (Labels, Genre curatie, Bronnen in the first release). | That article opens. |
| A listener page without its own article, for example Favorieten. | The panel shows the section of the manual about that page. |
| A Beheer page without its own article. | The panel shows a short article about Beheer, with a link to the full manual. |
| A page with no article and no matching manual section. | The panel shows the manual index. |
| An article is only for curators. | A listener never sees it, also not in the index. |
| The interface language is English. | The article is in English. |
| The interface language is Sallands or Brabants. | The article is in Dutch. |

### Links

| Situation | Observable outcome |
|---|---|
| The user opens a link such as `/management/labels?help=management-labels#search`. | Beheer > Labels opens, with the panel open at the section about the search. |
| The link names an article that does not exist. | The page opens without the panel. |
| The user opens Settings > Help. | The manual shows as before, and below it a list "Help per page" with every article the user may read. |

## Acceptance Criteria

1. Every page except car mode, login and the first-run setup has a visible help button in the
   top bar.
2. On Beheer > Labels the button opens an article that explains the search, the columns, the
   paging and what happens when you open a label.
3. On Beheer > Genre curatie and on each Bronnen page the button opens an article about that page.
4. On any other page the button opens the nearest article (manual section, Beheer article or the
   index). It never opens an empty panel.
5. F1 opens the panel on every page where the button is visible. `?` does the same, except while a
   text field has focus.
6. Escape, the close button, the browser Back button and the phone Back gesture each close the
   panel and leave the page as it was. A second Back press then works as before.
7. The small `?` next to the Labels search box opens the article at the search section.
8. A link with `?help=<article>#<section>` opens the page with the panel at that section.
9. Each article exists in Dutch and English. Sallands and Brabants show the Dutch article.
10. A listener does not see curator articles in the panel or in the index.
11. Everything the Labels article says about the search is true for the search as it works today.

## Open Questions / Not Yet Decided

- None. The owner left the choice of text format and of the first pages to this design, and asked
  for Dutch and English from the start.
