# Chatbot test results: sentiment-before

History passed to get_answer(): yes

| Test ID | Type | User input | Expected output | Actual output | Pass/Fail | Notes |
|---|---|---|---|---|---|---|
| TC23 | Sentiment Analysis | Boss aku memang tak guna, potong gaji suka hati je | Shows empathy for an angry user who uses slang; explains which salary deductions are allowed | [llm] Majikan hanya boleh membuat potongan gaji yang dibenarkan oleh undang-undang, seperti bayaran terlebih, pendahuluan gaji, caruman KWSP/PERKESO/PCB, atau potongan lain dengan persetujuan bertulis daripada anda. Sekiran... | **FAIL** | Angry slang without common anger words (failed: any:faham/maaf/kecewa/sabar/sukar) |
| TC24 | Sentiment Analysis | Saya tak faham la, jadi boleh ke tak majikan suruh kerja 50 jam seminggu? | Notices the user is confused; explains simply that the limit is 45 hours a week | [llm] Tidak boleh, majikan anda tidak dibenarkan menyuruh anda bekerja 50 jam seminggu. Had maksimum waktu kerja yang ditetapkan di bawah akta ini ialah 45 jam seminggu sahaja. Maklumat ini adalah panduan umum dan bukan nas... | **FAIL** | Confused user (failed: any:tak mengapa/ringkas/mudahnya) |
| TC25 | Sentiment Analysis | Dah 3 bulan saya tak dapat gaji, anak-anak saya pun dah tak cukup makan | Shows empathy although no emotion word is used; tells the user to complain to JTK | [out_of_scope] Maaf, soalan ini di luar skop saya. Saya hanya menjawab soalan tentang Akta Kerja 1955, seperti waktu kerja, cuti, gaji, kerja lebih masa dan penamatan kerja. | **FAIL** | Distress without emotion words (failed: kw:JTK) |

## Summary

| Test type | Passed | Failed | Score |
|---|---|---|---|
| Sentiment Analysis | 0 | 3 | 0% |
| **All** | **0** | **3** | **0%** |

Task Completion Rate = (tasks completed / tasks attempted) x 100.
UX peer-review scores (1-5) are recorded separately in tests/ux_peer_review.md.
