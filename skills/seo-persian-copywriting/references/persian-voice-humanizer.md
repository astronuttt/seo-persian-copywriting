## 3. Voice — the style that gets accepted

Calibrate against the ✅ samples in `persian-humanizer`
(`references/samples.md`) and
put them INSIDE the prompt as few-shot. Rule lists alone do not prevent a
«حس AI می‌ده» rejection.

**Accepted rules:**
- **Third person, formal, informative.** No direct address: «شما»، «می‌توانید»،
  «باید بدانید»، «تصور کنید» banned. Colloquial openers («می‌شود آن را در کیف گذاشت»)
  read as AI, not human.
- **Subject must be animate/concrete, verb must be an action.** Reject inanimate
  subject + bureaucratic passive: «انرژی دستگاه از باتری … تأمین می‌شود»،
  «سنسور … را انجام می‌دهد»، «برخوردار است»، «صورت می‌گیرد»، «بهره می‌برد».
  Use می‌کند، می‌زند، می‌فهمد، نگه می‌دارد، جا می‌شود.
- **Every sentence affirmative.** No limitation clause, no «نیست / نمی‌شود / ندارد /
  نشده / کافی نیست», and no bare «بدون X» clause. A limit becomes a positive use-case
  («برای ته‌ریش طراحی شده است») or is left out. No negative certification claims either
  («تأیید نشده است» asserts a certification nobody stated).
- **No coined adjectives** («چاپ آنی»، «هوشمند»، «بهینه») and **no three-item noun
  lists** («فروشگاهی، انبارها و خدمات توزیع کالا»). Pick ONE real situation.
- **Banned opener by name:** «برای کسی که X می‌خواهد و Y برایش مهم نیست…» and its twin
  «اگر به‌دنبال دستگاهی هستید که…». Also banned: «برند X مدل Y را عرضه کرده است»,
  «در دنیای پرشتاب امروز», rephrasing the H1 as paragraph 1. Open with the product
  and its main job in third person.
- **Mild sensory adjectives are allowed** («خوش‌دست»، «جمع‌وجور»، «انعطاف‌پذیر»، «متعادل»).
- **Show mechanism, not adjective:** give the physical/numeric reason (braided nylon
  jacket, N52 magnet, 304 stainless) instead of «بسیار باکیفیت».
- **Rhythm:** mix short direct sentences (<15 words) with supporting ones (max 25);
  each sentence states ONE fact (ASD-STE100). Never cycle synonyms for one concept —
  pick one term once (only «درگاه», only «تنظیمات»).
- **Few-shot from OUR accepted copy:** once a product is approved, its final
  `out/<id>/desc.html` is the best calibration text. Paste two accepted bodies verbatim
  into the next prompt.
- After generating, grep the sanitized HTML for every banned pattern; each must return 0.

**Banned AI patterns (with fixes):**

| Pattern | Banned examples | Fix |
|---|---|---|
| Puffery | انقلابی، بی‌نظیر، منحصربه‌فرد، تحولی شگرف، راهکار نوآورانه، فوق‌العاده، شگفت‌انگیز، غول، شاهکار، خارق‌العاده | delete adjective; give physical material/number |
| Formulaic openers | در دنیای پرشتاب امروز، در عصر حاضر، با توجه به پیشرفت روزافزون، اگر به دنبال… هستید، با افتخار معرفی می‌کند | open with product name + main use case |
| Platitudes/nagging | داشتن کابل باکیفیت امری ضروری است، همان‌طور که می‌دانید… | delete |
| Fake contrast | نه‌تنها … بلکه، این فقط یک … نیست | two simple positive sentences |
| Rhetorical questions | شاید بپرسید توان شارژر چقدر است؟ در پاسخ باید گفت… | state directly |
| Vague authority | کارشناسان معتقدند، گزارش‌ها نشان می‌دهند، تحقیقات ثابت کرده | cite source or drop the claim |
| Emotional ending | از خرید خود نهایت لذت را ببرید، انتخابی بی‌نقص که پشیمان نمی‌شوید | end on a spec/function |

*(Full word list: `references/banned-patterns.json`; before/after samples in `references/samples.md`.)*

**5-step humanize pass:** (1) scan for puffery/openers/run-ons → (2) replace vague adjectives
with mechanisms/specs → (3) split long sentences to one-fact statements → (4) self-audit
«آیا هنوز بوی انشا یا تبلیغات تلویزیونی می‌دهد؟» and prune → (5) orthography check (ZWNJ).
On rejection, never rewrite from scratch twice: take the version the owner preferred (keep
`gemini_vN.txt` on disk), swap only the sentences he named, show the diff.
