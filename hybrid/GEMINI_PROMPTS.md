# Gibrid test: Gemini uchun rasm promptlari

**Usul:** Gemini rasmlarni chizadi. Claude ularni kod bilan jonlantiradi (kamera, parallaks, nafas olish,
ko'z qisish, og'iz harakati, montaj, subtitr) va o'zbekcha ovoz qo'shadi.

**Test sahna (≈20 s, 9:16):** *"Anor buvi va o'g'irlangan tort"*. Bu original syujet va original personajlar,
boshqa kanaldan nusxa emas.

> Olmachaning tug'ilgan kuni. Anor buvi hovlida so'riga tort qo'yib, ichkariga choy olgani kiradi.
> Qo'shni bola Pomidor devordan oshib tortni o'g'irlaydi. Olmacha yig'laydi. Buvi chiqib qoladi,
> Pomidorning yuzidagi kremni ko'radi va qosh chimiradi. Pomidor uyalib, tortni qaytaradi.
> Oxirida uchalasi so'rida birga tort yeyishadi.

---

## Qanday ishlatiladi (bosqichlar)

1. Gemini ilovasida **Task** bo'limini oching.
2. Pastdagi **1-PROMPT (BOSH PROMPT)**ni to'liq nusxalab tashlang.
3. Gemini avval 3 ta personaj varag'ini chizadi. **Ularni ko'rib tasdiqlang.** Yoqmasa, qayta
   chizdiring. Keyingi hamma rasm shu varaqqa tayanadi, shuning uchun bu eng muhim qadam.
4. Tasdiqlagach, Gemini qolgan rasmlarni ro'yxat bo'yicha chizadi.
5. Hamma rasmni fayl nomi bilan yuklab, **bitta ZIP** qilib menga yuboring yoki Google Drive'dagi bitta
   papkaga soling (Drive'dan o'zim o'qiy olaman).
6. Task yaxshi ishlamasa yoki kunlik limit tugasa, pastdagi **2–5-promptlar**ni alohida-alohida ishlating.

**Jami:** ≈ 42 ta rasm. Limit chiqsa, kunlarga bo'ling: 1-kun personajlar, 2-kun pozalar, 3-kun fonlar.

---

## Nega promptlar aynan shunday yozilgan

| Qoida | Sababi |
|---|---|
| Personaj **tekis kulrang fonda, soyasiz** | Fonni kesish dasturi (rembg) toza kesadi. Yashil fon ishlatilmaydi, chunki personaj rangiga o'tib qoladi |
| **Butun tana kadrda**, atrofida bo'sh joy bor | Kod kamerani yaqinlashtiradi. Kesilgan oyoq-qo'lni qaytarib bo'lmaydi |
| **Bir xil kamera balandligi va masshtab** | Hamma pozalar bir-biriga almashganda personaj sakrab ketmaydi |
| **Yorug'lik doim chapdan iliq quyosh, o'ngdan sovuq kontur nur** | Personaj va fon bir sahnadagidek ko'rinadi, "yopishtirilgan" bo'lib qolmaydi |
| **Fonlar odamsiz, personajsiz** | Personajlarni kod o'zi qo'yadi va harakatlantiradi |
| **Og'iz va ko'z variantlari aynan shu rasmni tahrirlash orqali** | Og'iz va ko'z almashganda boshqa hech narsa qimirlamaydi. Lip-sync shu bilan ishlaydi |
| Har rasmda **reference varaqni ilova qilish** | Personaj yuzi, kiyimi va rangi o'zgarmaydi |
| Prompt **ingliz tilida** | Rasm modellari inglizcha promptni aniqroq bajaradi. Tushuntirishlar o'zbekcha |

---

## 1-PROMPT: BOSH PROMPT (Task bo'limiga to'liq tashlang)

```
You are my image production assistant for an animated short film. Generate ALL images listed below,
one by one, in order, and label each image with its exact FILE NAME. Character consistency is the #1
priority: every character must look IDENTICAL in every image (same head shape, same colors, same
clothes, same patterns, same proportions).

=== GLOBAL STYLE (apply to every image) ===
High-end 3D animated feature film style, like a modern family animation movie still. Soft
subsurface-scattered skin, detailed fruit-skin texture, big expressive eyes, glossy highlights,
cinematic lighting. Key light: warm golden late-afternoon sun from the LEFT. Rim light: soft cool
blue from the RIGHT. Vivid but natural colors. Vertical 9:16 format, highest resolution available.
No text, no letters, no logos, no watermark, no frames, no borders.

=== CHARACTERS ===
1) ANOR BUVI: a kind, strict grandmother whose head is a ripe deep-red POMEGRANATE with a small
   golden-brown crown on top. Warm brown eyes, small round glasses on a thin gold chain, gentle
   wrinkles, rosy cheeks. Wears a white cotton headscarf tied under the chin, a long dress in bright
   Uzbek KHAN-ATLAS ikat pattern (magenta, yellow, turquoise zigzag waves), a dark green velvet vest,
   and soft brown slippers. Short, round, plump body. Height: 1.0 (reference unit).

2) OLMACHA: a 7-year-old boy whose head is a shiny GREEN-YELLOW APPLE with a short brown stem and one
   small leaf on top. Big hazel eyes, freckles, a gap in his front teeth. Wears a black-and-white
   embroidered Uzbek DOPPI skullcap, a light-blue t-shirt with a small white star, navy shorts and
   red sneakers. Small body, height 0.75 of Anor Buvi.

3) POMIDOR: a mischievous 11-year-old neighbor boy whose head is a round glossy RED TOMATO with a
   spiky green stem crown like messy hair. Narrow sly eyes, wide grin, one missing tooth. Wears an
   orange-and-black tracksuit jacket open over a yellow t-shirt, black sweatpants, white sneakers
   with green laces. Lanky body, height 1.05 of Anor Buvi.

=== RULES FOR CHARACTER IMAGES (files starting with C_) ===
- FULL BODY, head to toe fully inside the frame, character centered, empty margin around them.
- Background: plain flat seamless LIGHT GRAY (#D9D9D9), no floor, no shadow on the background,
  no props unless the file says so.
- Camera at the character's chest height, straight on, 50mm lens look, same scale in every pose.
- ALWAYS use the approved character sheet (C_00) of that character as reference.

=== RULES FOR MOUTH/EYE EDITS (files ending in _mO, _mA, _blink) ===
- Edit the given base image. Change ONLY the mouth (or only the eyes). Everything else must stay
  pixel-identical: pose, position, size, colors, lighting, background.

=== RULES FOR BACKGROUNDS (files starting with B_) ===
- NO characters, NO people, NO animals, completely empty set, as if waiting for actors.
- Same lighting as above (warm sun from the left), eye-level camera, deep focus, 9:16.

=== STEP 1: make these 3 images first, then STOP and show them to me for approval ===
C_ANOR_00_sheet   - Anor Buvi character turnaround sheet: front, 3/4, side, back views side by side
                    on light gray background, full body, same scale.
C_OLMA_00_sheet   - Olmacha turnaround sheet, same layout.
C_POMI_00_sheet   - Pomidor turnaround sheet, same layout.

=== STEP 2: after my approval, make the rest ===
ANOR BUVI (reference: C_ANOR_00_sheet)
C_ANOR_01_neutral     - standing, hands folded in front, calm kind smile, mouth closed
C_ANOR_01_neutral_mO  - edit of 01: mouth half open, talking
C_ANOR_01_neutral_mA  - edit of 01: mouth wide open "ah"
C_ANOR_01_blink       - edit of 01: eyes closed
C_ANOR_02_tray        - walking to the right, carrying a round tray with a white teapot and two
                        blue-and-white Uzbek tea bowls (piyola), smiling
C_ANOR_03_angry       - hands on hips, one eyebrow raised, stern suspicious look, mouth closed
C_ANOR_03_angry_mO    - edit of 03: mouth open, scolding
C_ANOR_04_surprised   - both hands up near cheeks, eyes wide, mouth "O"
C_ANOR_05_laugh       - laughing warmly, eyes squinted, one hand on chest

OLMACHA (reference: C_OLMA_00_sheet)
C_OLMA_01_happy       - standing, excited big smile, hands clasped, mouth closed
C_OLMA_01_happy_mO    - edit of 01: mouth open, talking
C_OLMA_01_blink       - edit of 01: eyes closed
C_OLMA_02_cry         - crying loudly, big tears, fists at eyes, mouth wide open
C_OLMA_03_point       - pointing to the right with his arm fully stretched, shocked face
C_OLMA_04_sad         - standing, shoulders down, sad face, small tear, mouth closed
C_OLMA_05_eat         - holding a small plate with a slice of cake, happy, cream on his cheek

POMIDOR (reference: C_POMI_00_sheet)
C_POMI_01_sneak       - tiptoeing to the right, bent forward, finger on lips, sly grin
C_POMI_02_cake        - running to the left holding a big round birthday cake, cream on his face,
                        evil happy grin
C_POMI_03_caught      - frozen, shoulders up, eyes wide, nervous smile, sweat drop, cream on face,
                        holding the cake
C_POMI_03_caught_mO   - edit of 03: mouth open, stammering
C_POMI_04_sorry       - head down, ashamed, holding the cake out with both hands, cream on face
C_POMI_05_eat         - sitting cross-legged, happily eating a slice of cake, mouth closed
C_POMI_04_blink       - edit of 04: eyes closed

PROPS (plain light gray background, no shadow, centered, front view, 3/4 from above)
P_CAKE_full     - a round two-layer birthday cake, white cream, red strawberries, seven candles
P_CAKE_bitten   - the SAME cake with a big bite and finger marks taken out of it
P_TEAPOT        - white Uzbek teapot with blue cotton-flower (paxta) pattern

BACKGROUNDS (no characters!)
B_01_hovli_wide   - Uzbek family courtyard (hovli) at golden hour: a raised wooden tapchan (so'ri)
                    covered with a red patterned carpet and cushions, a low table on it, grapevine
                    trellis overhead with hanging grapes, a clay tandir oven, a mulberry tree,
                    blue-painted wooden gate, mud-brick wall on the right side, string of colored
                    birthday flags. Wide establishing shot.
B_02_sori_close   - closer view of the same tapchan and low table, embroidered tablecloth, bowls of
                    fruit, bread (non), an EMPTY space in the center of the table where a cake
                    will go. Eye level.
B_03_wall         - the mud-brick wall between two courtyards, grapevine leaves over it, a wooden
                    ladder leaning on the neighbor side, blue sky. Low angle.
B_04_doorway      - the open doorway from the house into the courtyard, carved wooden door, warm
                    light inside, view from the courtyard toward the house.
B_05_sky          - golden-hour sky above the courtyard seen from below through grapevine leaves,
                    for transitions.

When everything is done, list all file names you produced, and tell me which ones could not be
made so I can request them again.
```

---

## 2-PROMPT: Bitta personaj varag'i (Task ishlamasa)

```
[GLOBAL STYLE from the main prompt]
Character turnaround sheet of <PERSONAJ TAVSIFI, bosh promptdan nusxalang>.
Four views side by side: front, three-quarter, side profile, back. Full body, head to toe, same
scale, plain flat light gray (#D9D9D9) background, no shadow, no text, no labels. Vertical 9:16.
```

## 3-PROMPT: Poza (reference varaqni ilova qiling)

```
Use the attached character sheet as the exact reference. Keep the character 100% identical:
same head, colors, clothes, patterns, proportions.
Pose: <POZA TAVSIFI, ro'yxatdan>.
Full body, head to toe inside the frame, centered, empty margin. Plain flat light gray (#D9D9D9)
background, no floor, no shadow. Camera at chest height, straight on, same scale as the sheet.
Warm golden key light from the left, cool blue rim light from the right. High-end 3D animated
feature film style. Vertical 9:16. No text.
```

## 4-PROMPT: Og'iz yoki ko'zni tahrirlash (asosiy pozani ilova qiling)

```
Edit this exact image. Change ONLY the mouth: <mouth half open as if talking / mouth wide open
"ah" / mouth round "O">. Do not change anything else: same pose, same position, same size, same
colors, same lighting, same background. Pixel-identical except the mouth.
```
(Ko'z uchun: `Change ONLY the eyes: eyes gently closed, as in a blink.`)

## 5-PROMPT: Fon

```
<FON TAVSIFI, ro'yxatdan>.
Completely empty set: no characters, no people, no animals. Warm golden late-afternoon sun from the
left, long soft shadows, cinematic depth, eye-level camera, deep focus. High-end 3D animated feature
film style background. Vertical 9:16, highest resolution. No text.
```

---

## Tekshirish ro'yxati (yuborishdan oldin)

- [ ] Har rasmda personajning yuzi, kiyimi va atlas naqshi bir xil.
- [ ] Personaj rasmlarida fon tekis kulrang, soya va pol yo'q.
- [ ] Oyoq, qo'l va bosh kadrdan chiqib ketmagan.
- [ ] `_mO`, `_mA`, `_blink` rasmlari asosiy rasm bilan ustma-ust tushadi (faqat og'iz yoki ko'z farq qiladi).
- [ ] Fonlarda hech kim yo'q.
- [ ] Fayl nomlari ro'yxatdagidek.

Biror rasm chiqmasa, ham mayli: men kod bilan o'rnini to'ldiraman. Masalan, og'iz varianti bo'lmasa,
og'izni kodda o'zim chizaman.
