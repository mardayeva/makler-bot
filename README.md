# Makler Telegram Bot (Python, aiogram)

## Ishga tushirish
1) `.env` fayl yarating va `.env.example` dagi qiymatlarni to‘ldiring.
2) Kutubxonalarni o‘rnating:

```bash
pip install -r requirements.txt
```

3) Botni ishga tushiring:

```bash
python app.py
```

## Eslatma
- Kanal a’zolik tekshiruvi ishlashi uchun botni kanalga **admin** qilib qo‘ying.
- `STICKER_FILE_ID` bo‘lsa, bot startda stiker yuboradi.

## Oqim
- `/start` → kanalga obuna tekshiradi → ro‘yxatdan o‘tish (telefon) → menyu.
- `Sotish` → `Uy/Moshina` → rasmlar → matn → e’lon saqlanadi.
- `Sotib olish` → `Uy/Moshina` → mavjud e’lonlar ko‘rsatiladi.
