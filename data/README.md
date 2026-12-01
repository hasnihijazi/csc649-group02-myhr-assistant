# Data

This folder holds the custom dataset for the MyHR Assistant & Legal Hub Chatbot.

## Files

| File | Description |
|------|-------------|
| `akta_kerja_qa.csv` | Question-answer pairs on the Employment Act 1955 |

## Format

CSV with these columns:

| Column | Description |
|--------|-------------|
| `Question` | A question a user might ask |
| `Answer` | Our own answer, written or summarised by the team |
| `Category` | Topic, for example Waktu Kerja, Cuti, Gaji & OT |
| `Reference` | Section of the Employment Act 1955 the answer is based on |

## Sources

- Employment Act 1955 (Act 265), including the Employment (Amendment) Act 2022, in force 1 January 2023
- Employment (Limitation of Overtime Work) Regulations 1980 (Peraturan-Peraturan Kerja (Had Kerja Lebih Masa) 1980)
- Employment (Termination and Lay-Off Benefits) Regulations 1980 (Peraturan-Peraturan Kerja (Faedah Penamatan dan Rentikan Sementara) 1980)
- Minimum Wages Order 2024 (Perintah Gaji Minimum 2024)
- Industrial Relations Act 1967, Section 20 (unfair dismissal)
- Anti-Sexual Harassment Act 2022
- Department of Labour Peninsular Malaysia (JTKSM): https://jtksm.mohr.gov.my

The pairs marked `Luar Skop` (out of scope) have no legal source; they teach
the chatbot which questions to refuse.

## Data rules

- No personal data (names, IC numbers, phone numbers, records).
- Answers are written in our own words or summarised from the cited sources. No long copied text.
