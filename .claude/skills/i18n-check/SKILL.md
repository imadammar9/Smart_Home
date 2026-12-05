---
name: i18n-check
description: Check that every English text in the app has an Arabic translation and the other way round. Use after adding or changing any user-facing text in index.html or guest.html, and before a deploy.
---

# Arabic / English check

Run from the project root:

```
node .claude/skills/i18n-check/check_i18n.js
```

It reads the `const T={ en:{...}, ar:{...} }` table in `index.html` and `guest.html` and reports:

- keys present in one language and missing in the other
- Arabic entries that are still identical to the English (probably untranslated)
- keys used as `t('key')` in the page that are not in the table
- entries that are a function in one language and plain text in the other

Exit code 0 means clean, 1 means there are findings.

When fixing findings:
- Write natural Arabic as used in Jordan for a premium service, not a word-for-word translation.
- Keep brand names, Wi-Fi names and numbers as they are. If a value is meant to be identical in both
  languages, add its key to `SAME_OK` at the top of the script.
- Message templates (functions) must take the same arguments in both languages.
- After editing, run the script again and check the page once in Arabic for right-to-left layout.
