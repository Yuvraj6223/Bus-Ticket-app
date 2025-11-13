import uuid
import datetime
from reportlab.pdfgen import canvas
from io import BytesIO

def gen_booking_ref():
    return "BKG-" + uuid.uuid4().hex[:10].upper()

# Produce PDF bytes for ticket (simple)
def generate_ticket_pdf(booking, passengers):
    buffer = BytesIO()
    c = canvas.Canvas(buffer)
    c.setFont("Helvetica", 14)
    c.drawString(50, 800, f"Booking Reference: {booking.booking_ref}")
    c.drawString(50, 780, f"Status: {booking.status}")
    c.drawString(50, 760, f"Total: ₹{booking.total_amount:.2f}")
    y = 720
    for p in passengers:
        c.drawString(50, y, f"Seat {p.seat_no}: {p.name} ({p.gender}), Age {p.age}")
        y -= 20
    c.showPage()
    c.save()
    buffer.seek(0)
    return buffer.getvalue()

# seat adjacency helper for 2x2 layout (we assume seats numbered 1..40 top-to-bottom left-right)
def adjacent_seats(seat_no):
    # map seat numbers to their row/col (col 0-left, 1-right per side)
    # We'll define rows of 4 seats: left window(1) left aisle(2) right aisle(3) right window(4)
    # seat indices 1..40 -> row = (seat-1)//4, col = (seat-1)%4
    seat = seat_no
    row = (seat - 1)//4
    col = (seat - 1)%4
    adj = []
    # left pair (cols 0 & 1) and right pair (cols 2 & 3)
    if col in (0,1):
        pair_cols = [0,1]
    else:
        pair_cols = [2,3]
    for c in pair_cols:
        s = row*4 + c + 1
        if s != seat_no:
            adj.append(s)
    return adj
