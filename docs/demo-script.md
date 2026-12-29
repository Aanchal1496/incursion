# Paardarshi · Four-minute demo

Record the local app at normal zoom. Keep the default screening settings. Open the linked records in advance and hide any browser profile details. Show the application throughout. The pauses below allow time for switching views and reading fields.

## 0:00–0:20 · [Overview](http://127.0.0.1:3000/)

“Suppose your department awards a flood repair contract worth almost seven crore rupees. What can you verify about the competition? Paardarshi brings together 46,608 public tenders from Assam and Himachal Pradesh. Let’s investigate one, starting with the original records.”

## 0:20–0:55 · [Search](http://127.0.0.1:3000/?view=tenders) and [source repair](http://127.0.0.1:3000/?view=tender&id=AS-2022_DoWR_24682_3)

Type 2022_DoWR_24682_3, open the result and select **Source evidence** below the timeline. Show raw and normalised fields.

“This Assam tender covers flood damage along the Brahmaputra. The recorded award is about ₹6.75 crore. The processed spreadsheet says five bidders, but this batch had misaligned data. We matched the original tender CSV by ID and counted distinct bid numbers. There was one. You can see the repair, the original value and the exact source references, including row 30,297 of the processed file.”

## 0:55–1:35 · Receipts

Select **Flag receipts**. Show the short bidding window and expand **Single bid**. Open **Screening rules** at the top, change **Shorter than (days)** from 15 to 5 and choose **Recalculate**. After showing the change, use **Custom rules** and **Reset defaults**.

“Bidding opened on April 7 at ten in the morning and closed on April 12 at two in the afternoon. That’s five completed days. Five is below our 15-day threshold. This indicator is common in Assam, triggering on 62.2 percent of the tenders we could evaluate. A shorter window may reflect urgency. Now set the threshold to five. Exactly five is no longer below it. The single-bid result stays because the record still shows one bidder in an open procedure. Risk indicators are not proof of corruption.”

## 1:35–2:00 · [Himachal evidence](http://127.0.0.1:3000/?view=tender&id=HP-2018_HIMUD_25303_1) and [missing fields](http://127.0.0.1:3000/?view=tender&id=AS-2020_DCA_18748_75)

“Here, the publisher linked a Himachal tender to CPPP award information. Our receipt identifies the source row and the assumption that ‘limited’ means open for this dataset. Reviewers can disable that assumption. In this other record we lack the dates needed to calculate the window. Missing information is explicitly marked.”

## 2:00–2:35 · [Award comparisons](http://127.0.0.1:3000/?view=prices)

Point to the median, cutoff, a dot and the GeM evidence panel.

“We compare each recorded award with its estimate. An unusually high ratio exceeds the third quartile plus one and a half times the interquartile range. Open a point to inspect the figures. This compares whole tenders. For a unit price, we need matching specifications and quantities. This GeM result covers 46 units of equipment without a verified common specification. We show its ten-day window and seven participants, and exclude it from unit pricing. One bid cannot establish a market price.”

## 2:35–3:10 · [Amendments](http://127.0.0.1:3000/?view=tender&id=AS-2020_APGC_17025_1) and [co-bids](http://127.0.0.1:3000/?view=network)

Show rejection statuses and amendment rows. Select a line and open a shared tender.

“Here two of three bids met the disqualification rule. Five recorded amendment entries also exceeded our threshold of three. Every receipt shows where the count came from. Across Assam, these lines connect suppliers who appeared in the same competitions. Select a pair and open a tender to check both bidder codes. Repeated participation alone is not evidence of collusion.”

## 3:10–4:00 · [Evidence and RTI](http://127.0.0.1:3000/?view=tender&id=AS-2022_DoWR_24682_3)

Open Printable view. Return, select Prepare RTI draft, edit a line and save as text.

“Back at the flood repair tender, I can download a standalone evidence brief with the tender ID, OCID, source rows, formulas, thresholds and limitations. I can also print it to PDF. The editable information request asks for the approved schedule and bid evaluation records. It asks for documents without presuming misconduct. I can revise the wording and download it privately. Paardarshi sends nothing. What began as a surprising number is now a question anyone can check against the original record.”
