# Raw Inside Airbnb source files

The four raw extracts used by the project are intentionally not committed to this repository. Download the Albany, New York snapshot dated 15 February 2026 from [Inside Airbnb – Get the Data](https://insideairbnb.com/get-the-data/) and place the files here with these exact names:

- `listings.csv.gz`
- `calendar.csv.gz`
- `reviews.csv.gz`
- `neighbourhoods.csv`

The Python loader expects these local paths. The packaged snapshot described in the project guide contains 453 listings, 165,345 calendar rows, 27,892 reviews and 15 wards. This snapshot has no prices in the listings or calendar extracts; revenue measures are therefore empty/zero for this snapshot.
