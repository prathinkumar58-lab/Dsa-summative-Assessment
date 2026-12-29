"""60 synthetic, non-PII lost and found records + sample FIFO claims.

Carefully designed to showcase:
  - >= 50 synthetic records (60 total: 30 lost, 30 found)
  - Duplicate item names (e.g., Black Water Bottle, Student ID Card, Wireless Earbuds)
  - High-confidence matching lost/found pairs (exact name, location, close dates)
  - No-match lost cases (unique category/name/location with zero found matches)
  - Multiple pending claims in FIFO order (including 2 claims on the same item)
"""

from __future__ import annotations

from typing import Any, Dict, List

CATEGORIES = [
    "ID Cards",
    "Electronics",
    "Water Bottles",
    "Books & Notes",
    "Keys",
    "Accessories",
    "Bags & Pouches",
    "Sports Gear",
    "Lab Equipment",
    "Musical Gear",  # Used for guaranteed no-match test cases
]

CAMPUS_LOCATIONS = [
    "Central Library",
    "Lecture Hall Complex",
    "Main Canteen",
    "Computer Lab 2",
    "Hostel Block A",
    "Hostel Block B",
    "Auditorium",
    "Sports Ground",
    "Administration Block",
    "Parking Lot",
    "Bus Stop",
    "Physics Lab",
]

SEED_ITEMS: List[Dict[str, Any]] = [
    # --- High-confidence Lost/Found Pairs & Duplicates ---
    {"id": "CF-1001", "item_name": "Black Water Bottle", "category": "Water Bottles", "description": "Matte black 750ml steel flask with blue cap scratch.", "location": "Central Library", "date": "2026-12-01", "report_type": "lost", "status": "active", "reporter_alias": "Student-01"},
    {"id": "CF-1002", "item_name": "Black Water Bottle", "category": "Water Bottles", "description": "750ml matte black steel bottle found near reading desk 4.", "location": "Central Library", "date": "2026-12-02", "report_type": "found", "status": "active", "reporter_alias": "Librarian-Desk"},
    {"id": "CF-1003", "item_name": "Black Water Bottle", "category": "Water Bottles", "description": "Black insulated bottle with gym sticker on side.", "location": "Sports Ground", "date": "2026-12-04", "report_type": "found", "status": "active", "reporter_alias": "Coach-Office"},
    {"id": "CF-1004", "item_name": "Student ID Card", "category": "ID Cards", "description": "B.Tech CSE lanyard card with transparent holder (synthetic alias: Alex-24).", "location": "Main Canteen", "date": "2026-12-03", "report_type": "lost", "status": "active", "reporter_alias": "Alex-24"},
    {"id": "CF-1005", "item_name": "Student ID Card", "category": "ID Cards", "description": "Blue lanyard ID card left on table 7 (synthetic alias: Alex-24).", "location": "Main Canteen", "date": "2026-12-03", "report_type": "found", "status": "active", "reporter_alias": "Canteen-Staff"},
    {"id": "CF-1006", "item_name": "Student ID Card", "category": "ID Cards", "description": "ECE department card in green pouch (synthetic alias: Riya-18).", "location": "Bus Stop", "date": "2026-12-05", "report_type": "found", "status": "active", "reporter_alias": "Security-Gate"},
    {"id": "CF-1007", "item_name": "Wireless Earbuds", "category": "Electronics", "description": "White charging case with tiny dent near hinge.", "location": "Computer Lab 2", "date": "2026-12-06", "report_type": "lost", "status": "active", "reporter_alias": "Student-07"},
    {"id": "CF-1008", "item_name": "Wireless Earbuds", "category": "Electronics", "description": "White earbuds charging case found under terminal 12.", "location": "Computer Lab 2", "date": "2026-12-07", "report_type": "found", "status": "active", "reporter_alias": "Lab-Assistant"},
    {"id": "CF-1009", "item_name": "Wireless Earbuds", "category": "Electronics", "description": "Black earbuds case without left bud.", "location": "Lecture Hall Complex", "date": "2026-12-08", "report_type": "lost", "status": "active", "reporter_alias": "Student-09"},
    {"id": "CF-1010", "item_name": "Scientific Calculator", "category": "Electronics", "description": "Casio fx-991EX classwiz with initials 'NK' taped on back.", "location": "Lecture Hall Complex", "date": "2026-12-02", "report_type": "lost", "status": "active", "reporter_alias": "Student-10"},
    {"id": "CF-1011", "item_name": "Scientific Calculator", "category": "Electronics", "description": "Casio fx-991EX calculator left in LH-204 front row.", "location": "Lecture Hall Complex", "date": "2026-12-03", "report_type": "found", "status": "active", "reporter_alias": "Faculty-Desk"},
    {"id": "CF-1012", "item_name": "Blue Notebook", "category": "Books & Notes", "description": "Spiral DSA notes notebook with hash table diagrams.", "location": "Central Library", "date": "2026-12-09", "report_type": "lost", "status": "active", "reporter_alias": "Student-12"},
    {"id": "CF-1013", "item_name": "Blue Notebook", "category": "Books & Notes", "description": "Blue spiral notebook containing linked list sketches.", "location": "Central Library", "date": "2026-12-10", "report_type": "found", "status": "active", "reporter_alias": "Librarian-Desk"},
    {"id": "CF-1014", "item_name": "Bike Keychain", "category": "Keys", "description": "Silver bike key with red woven keychain tag.", "location": "Parking Lot", "date": "2026-12-05", "report_type": "lost", "status": "active", "reporter_alias": "Student-14"},
    {"id": "CF-1015", "item_name": "Bike Keychain", "category": "Keys", "description": "Single silver bike key on red fabric tag near bay B.", "location": "Parking Lot", "date": "2026-12-05", "report_type": "found", "status": "active", "reporter_alias": "Security-Gate"},
    {"id": "CF-1016", "item_name": "USB Flash Drive", "category": "Electronics", "description": "64GB metal SanDisk pendrive with blue string.", "location": "Computer Lab 2", "date": "2026-12-11", "report_type": "lost", "status": "active", "reporter_alias": "Student-16"},
    {"id": "CF-1017", "item_name": "USB Flash Drive", "category": "Electronics", "description": "64GB silver flash drive plugged into row 3 PC.", "location": "Computer Lab 2", "date": "2026-12-11", "report_type": "found", "status": "active", "reporter_alias": "Lab-Assistant"},
    {"id": "CF-1018", "item_name": "Black Backpack", "category": "Bags & Pouches", "description": "Canvas laptop bag with small mountain patch.", "location": "Auditorium", "date": "2026-12-04", "report_type": "lost", "status": "active", "reporter_alias": "Student-18"},
    {"id": "CF-1019", "item_name": "Black Backpack", "category": "Bags & Pouches", "description": "Black canvas backpack with embroidered patch behind row F.", "location": "Auditorium", "date": "2026-12-05", "report_type": "found", "status": "active", "reporter_alias": "Event-Team"},
    {"id": "CF-1020", "item_name": "Spectacles Case", "category": "Accessories", "description": "Hard brown magnetic glasses case with cleaning cloth.", "location": "Hostel Block A", "date": "2026-12-08", "report_type": "lost", "status": "active", "reporter_alias": "Student-20"},
    {"id": "CF-1021", "item_name": "Spectacles Case", "category": "Accessories", "description": "Brown hard case containing thin-frame spectacles.", "location": "Hostel Block A", "date": "2026-12-09", "report_type": "found", "status": "active", "reporter_alias": "Warden-Office"},
    {"id": "CF-1022", "item_name": "Laptop Charger", "category": "Electronics", "description": "65W USB-C black power adapter with velcro strap.", "location": "Lecture Hall Complex", "date": "2026-12-10", "report_type": "lost", "status": "active", "reporter_alias": "Student-22"},
    {"id": "CF-1023", "item_name": "Laptop Charger", "category": "Electronics", "description": "Black 65W Type-C charger left near wall socket LH-102.", "location": "Lecture Hall Complex", "date": "2026-12-11", "report_type": "found", "status": "active", "reporter_alias": "Faculty-Desk"},
    {"id": "CF-1024", "item_name": "Room Key Set", "category": "Keys", "description": "Two brass keys with wooden circle fob #209.", "location": "Hostel Block B", "date": "2026-12-12", "report_type": "lost", "status": "active", "reporter_alias": "Student-24"},
    {"id": "CF-1025", "item_name": "Room Key Set", "category": "Keys", "description": "Pair of brass hostel keys on round wooden tag.", "location": "Hostel Block B", "date": "2026-12-12", "report_type": "found", "status": "active", "reporter_alias": "Warden-Office"},
    {"id": "CF-1026", "item_name": "DSA Textbook", "category": "Books & Notes", "description": "Paperback algorithms book with yellow sticky flags.", "location": "Central Library", "date": "2026-12-13", "report_type": "lost", "status": "active", "reporter_alias": "Student-26"},
    {"id": "CF-1027", "item_name": "DSA Textbook", "category": "Books & Notes", "description": "Data structures paperback book with sticky notes inside.", "location": "Central Library", "date": "2026-12-14", "report_type": "found", "status": "active", "reporter_alias": "Librarian-Desk"},
    {"id": "CF-1028", "item_name": "Power Bank", "category": "Electronics", "description": "10000mAh grey portable charger with short cable.", "location": "Main Canteen", "date": "2026-12-14", "report_type": "lost", "status": "active", "reporter_alias": "Student-28"},
    {"id": "CF-1029", "item_name": "Power Bank", "category": "Electronics", "description": "Grey slim power bank picked up from coffee counter.", "location": "Main Canteen", "date": "2026-12-15", "report_type": "found", "status": "active", "reporter_alias": "Canteen-Staff"},
    {"id": "CF-1030", "item_name": "Badminton Racket", "category": "Sports Gear", "description": "Blue carbon racket in black zip cover.", "location": "Sports Ground", "date": "2026-12-06", "report_type": "lost", "status": "active", "reporter_alias": "Student-30"},
    {"id": "CF-1031", "item_name": "Badminton Racket", "category": "Sports Gear", "description": "Racket in black sleeve found beside court 2 bench.", "location": "Sports Ground", "date": "2026-12-07", "report_type": "found", "status": "active", "reporter_alias": "Coach-Office"},
    {"id": "CF-1032", "item_name": "Lab Coat", "category": "Lab Equipment", "description": "White cotton size M coat with pocket pen stain.", "location": "Physics Lab", "date": "2026-12-09", "report_type": "lost", "status": "active", "reporter_alias": "Student-32"},
    {"id": "CF-1033", "item_name": "Lab Coat", "category": "Lab Equipment", "description": "Medium white lab coat left on hanger near bench 5.", "location": "Physics Lab", "date": "2026-12-10", "report_type": "found", "status": "active", "reporter_alias": "Lab-Assistant"},
    {"id": "CF-1034", "item_name": "Wrist Watch", "category": "Accessories", "description": "Analog silver watch with dark leather strap.", "location": "Administration Block", "date": "2026-12-15", "report_type": "lost", "status": "active", "reporter_alias": "Student-34"},
    {"id": "CF-1035", "item_name": "Wrist Watch", "category": "Accessories", "description": "Silver dial leather-strap watch turned in at reception.", "location": "Administration Block", "date": "2026-12-16", "report_type": "found", "status": "active", "reporter_alias": "Admin-Desk"},
    {"id": "CF-1036", "item_name": "Pencil Pouch", "category": "Bags & Pouches", "description": "Teal zippered pouch with drafting pens and ruler.", "location": "Lecture Hall Complex", "date": "2026-12-11", "report_type": "lost", "status": "active", "reporter_alias": "Student-36"},
    {"id": "CF-1037", "item_name": "Pencil Pouch", "category": "Bags & Pouches", "description": "Teal stationery pouch containing black pens.", "location": "Lecture Hall Complex", "date": "2026-12-12", "report_type": "found", "status": "active", "reporter_alias": "Faculty-Desk"},
    # --- Additional varied campus items ---
    {"id": "CF-1038", "item_name": "Bus Pass Card", "category": "ID Cards", "description": "Route 14 semester transit card in clear sleeve.", "location": "Bus Stop", "date": "2026-12-17", "report_type": "lost", "status": "active", "reporter_alias": "Student-38"},
    {"id": "CF-1039", "item_name": "Bus Pass Card", "category": "ID Cards", "description": "Campus shuttle pass found near boarding pole.", "location": "Bus Stop", "date": "2026-12-18", "report_type": "found", "status": "active", "reporter_alias": "Security-Gate"},
    {"id": "CF-1040", "item_name": "Umbrella", "category": "Accessories", "description": "Compact navy foldable umbrella with curved handle.", "location": "Main Canteen", "date": "2026-12-16", "report_type": "found", "status": "active", "reporter_alias": "Canteen-Staff"},
    {"id": "CF-1041", "item_name": "Blue Water Bottle", "category": "Water Bottles", "description": "Clear blue 1L Tritan sports bottle.", "location": "Sports Ground", "date": "2026-12-17", "report_type": "found", "status": "active", "reporter_alias": "Coach-Office"},
    {"id": "CF-1042", "item_name": "Breadboard Kit", "category": "Lab Equipment", "description": "Small plastic box with jumper wires and LEDs.", "location": "Physics Lab", "date": "2026-12-18", "report_type": "found", "status": "active", "reporter_alias": "Lab-Assistant"},
    {"id": "CF-1043", "item_name": "Cricket Cap", "category": "Sports Gear", "description": "White cotton team cap with faded crest.", "location": "Sports Ground", "date": "2026-12-14", "report_type": "found", "status": "active", "reporter_alias": "Coach-Office"},
    {"id": "CF-1044", "item_name": "Engineering Drawing Tube", "category": "Bags & Pouches", "description": "Black telescopic sheet tube with shoulder strap.", "location": "Auditorium", "date": "2026-12-12", "report_type": "found", "status": "active", "reporter_alias": "Event-Team"},
    {"id": "CF-1045", "item_name": "Red Thermos Flask", "category": "Water Bottles", "description": "500ml stainless red travel thermos.", "location": "Administration Block", "date": "2026-12-13", "report_type": "found", "status": "active", "reporter_alias": "Admin-Desk"},
    {"id": "CF-1046", "item_name": "Discrete Math Book", "category": "Books & Notes", "description": "Hardcover textbook with faint pencil underlines.", "location": "Central Library", "date": "2026-12-19", "report_type": "found", "status": "active", "reporter_alias": "Librarian-Desk"},
    {"id": "CF-1047", "item_name": "Safety Goggles", "category": "Lab Equipment", "description": "Transparent wrap-around lab glasses.", "location": "Physics Lab", "date": "2026-12-15", "report_type": "found", "status": "active", "reporter_alias": "Lab-Assistant"},
    {"id": "CF-1048", "item_name": "Locker Key", "category": "Keys", "description": "Tiny brass padlock key numbered 42.", "location": "Central Library", "date": "2026-12-20", "report_type": "found", "status": "active", "reporter_alias": "Librarian-Desk"},
    {"id": "CF-1049", "item_name": "Steel Tiffin Box", "category": "Accessories", "description": "Two-tier stainless steel lunch box in blue bag.", "location": "Main Canteen", "date": "2026-12-19", "report_type": "lost", "status": "active", "reporter_alias": "Student-49"},
    {"id": "CF-1050", "item_name": "Library Reader Card", "category": "ID Cards", "description": "Temporary laminated reading card #L-09.", "location": "Central Library", "date": "2026-12-20", "report_type": "lost", "status": "active", "reporter_alias": "Student-50"},
    {"id": "CF-1051", "item_name": "Black Water Bottle", "category": "Water Bottles", "description": "500ml matte flask with carabiner clip.", "location": "Hostel Block B", "date": "2026-12-21", "report_type": "lost", "status": "active", "reporter_alias": "Student-51"},
    {"id": "CF-1052", "item_name": "Wireless Mouse", "category": "Electronics", "description": "Dark grey Logitech silent mouse with USB receiver.", "location": "Computer Lab 2", "date": "2026-12-21", "report_type": "lost", "status": "active", "reporter_alias": "Student-52"},
    {"id": "CF-1053", "item_name": "Wireless Mouse", "category": "Electronics", "description": "Grey compact wireless mouse turned in near row 1.", "location": "Computer Lab 2", "date": "2026-12-21", "report_type": "found", "status": "active", "reporter_alias": "Lab-Assistant"},
    {"id": "CF-1054", "item_name": "Football Knee Brace", "category": "Sports Gear", "description": "Elastic black knee support band.", "location": "Sports Ground", "date": "2026-12-20", "report_type": "lost", "status": "active", "reporter_alias": "Student-54"},
    {"id": "CF-1055", "item_name": "Vernier Caliper Box", "category": "Lab Equipment", "description": "Blue hinged instrument case for lab practical.", "location": "Physics Lab", "date": "2026-12-22", "report_type": "lost", "status": "active", "reporter_alias": "Student-55"},
    {"id": "CF-1056", "item_name": "Denim Jacket", "category": "Accessories", "description": "Faded blue jacket left on auditorium railing.", "location": "Auditorium", "date": "2026-12-22", "report_type": "found", "status": "active", "reporter_alias": "Event-Team"},
    {"id": "CF-1057", "item_name": "Green Hoodie", "category": "Accessories", "description": "Olive pullover hoodie with campus fest print.", "location": "Hostel Block A", "date": "2026-12-23", "report_type": "lost", "status": "active", "reporter_alias": "Student-57"},
    # --- Deliberate NO-MATCH lost cases (for F4 testing) ---
    {"id": "CF-1058", "item_name": "Acoustic Guitar Capo", "category": "Musical Gear", "description": "Brushed bronze spring capo left after practice.", "location": "Auditorium", "date": "2026-12-24", "report_type": "lost", "status": "active", "reporter_alias": "Student-58"},
    {"id": "CF-1059", "item_name": "Violin Rosin Block", "category": "Musical Gear", "description": "Amber rosin in dark velvet drawstring pouch.", "location": "Bus Stop", "date": "2026-12-25", "report_type": "lost", "status": "active", "reporter_alias": "Student-59"},
    {"id": "CF-1060", "item_name": "Blue Notebook", "category": "Books & Notes", "description": "Hardbound OS lab journal with teal bookmark.", "location": "Hostel Block B", "date": "2026-12-26", "report_type": "found", "status": "active", "reporter_alias": "Warden-Office"},
]

# Sample pending FIFO claims (includes 2 claims on CF-1002 to demonstrate multiple claims!)
SEED_CLAIMS: List[Dict[str, Any]] = [
    {
        "claim_id": "CLM-2001",
        "item_id": "CF-1002",
        "item_name": "Black Water Bottle",
        "claimant_alias": "Arjun-K (Sem5)",
        "proof_note": "750ml matte black flask with diagonal scratch near the blue cap and tiny dent underneath.",
        "status": "pending",
        "reviewer_note": "",
        "created_at": "2026-12-20 09:15:00",
        "reviewed_at": None,
    },
    {
        "claim_id": "CLM-2002",
        "item_id": "CF-1002",
        "item_name": "Black Water Bottle",
        "claimant_alias": "Meera-S (Sem3)",
        "proof_note": "Left a black bottle at Central Library around noon; cap might have a scratch.",
        "status": "pending",
        "reviewer_note": "",
        "created_at": "2026-12-20 10:02:00",
        "reviewed_at": None,
    },
    {
        "claim_id": "CLM-2003",
        "item_id": "CF-1008",
        "item_name": "Wireless Earbuds",
        "claimant_alias": "Kabir-R (Sem5)",
        "proof_note": "Paired Bluetooth name is 'KabirBuds-Pro' and hinge has a tiny pin-sized dent.",
        "status": "pending",
        "reviewer_note": "",
        "created_at": "2026-12-21 11:30:00",
        "reviewed_at": None,
    },
    {
        "claim_id": "CLM-2004",
        "item_id": "CF-1015",
        "item_name": "Bike Keychain",
        "claimant_alias": "Dev-P (Sem7)",
        "proof_note": "Red woven keychain has stitched initials 'DP' on the reverse side.",
        "status": "pending",
        "reviewer_note": "",
        "created_at": "2026-12-22 14:10:00",
        "reviewed_at": None,
    },
    {
        "claim_id": "CLM-2005",
        "item_id": "CF-1011",
        "item_name": "Scientific Calculator",
        "claimant_alias": "Nisha-K (Sem5)",
        "proof_note": "Back battery cover has white tape labeled 'NK' in black marker.",
        "status": "pending",
        "reviewer_note": "",
        "created_at": "2026-12-23 16:45:00",
        "reviewed_at": None,
    },
]
