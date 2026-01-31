import streamlit as st
import pandas as pd
from datetime import datetime, timedelta
from io import BytesIO
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
import plotly.express as px
import plotly.graph_objects as go

# --- Streamlit Page Setup ---
st.set_page_config(page_title="🏨 Hotel Management System", layout="wide")

# --- Custom CSS for Styling ---
st.markdown("""
    <style>
    /* Main background */
    .main {
        background-color: #E3F2FD;
    }
    
    /* Sidebar background */
    [data-testid="stSidebar"] {
        background-color: #42A5F5;
    }
    
    /* Sidebar text color */
    [data-testid="stSidebar"] .stMarkdown {
        color: white;
    }
    
    /* Radio button labels in sidebar */
    [data-testid="stSidebar"] label {
        color: white !important;
    }
    
    /* Header styling */
    h1, h2, h3 {
        color: #1565C0;
    }
    
    /* Metric labels */
    [data-testid="stMetricLabel"] {
        color: #1565C0;
    }
    
    /* Make dataframes more visible */
    [data-testid="stDataFrame"] {
        background-color: white;
    }
    </style>
""", unsafe_allow_html=True)

st.title("🏨 Hotel Management System")
st.markdown("Manage room bookings, payments, and see room availability on a calendar.")

# --- Initialize Session State ---
if "rooms" not in st.session_state:
    st.session_state.rooms = pd.DataFrame([
        {"Room No": 101, "Type": "Single", "Status": "Available", "Price": 2000, "Floor": 1, "Amenities": "WiFi, TV"},
        {"Room No": 102, "Type": "Double", "Status": "Available", "Price": 3000, "Floor": 1, "Amenities": "WiFi, TV, Mini-bar"},
        {"Room No": 103, "Type": "Single", "Status": "Available", "Price": 2000, "Floor": 1, "Amenities": "WiFi, TV"},
        {"Room No": 201, "Type": "Suite", "Status": "Available", "Price": 5000, "Floor": 2, "Amenities": "WiFi, TV, Mini-bar, Jacuzzi"},
        {"Room No": 202, "Type": "Double", "Status": "Available", "Price": 3000, "Floor": 2, "Amenities": "WiFi, TV, Mini-bar"},
        {"Room No": 203, "Type": "Suite", "Status": "Available", "Price": 5000, "Floor": 2, "Amenities": "WiFi, TV, Mini-bar, Jacuzzi"},
    ])

if "bookings" not in st.session_state:
    st.session_state.bookings = pd.DataFrame(columns=[
        "Booking ID", "Guest Name", "Phone", "Email", "Room No", "Check-in", 
        "Check-out", "Total Amount", "Payment Status", "Special Requests", "Booking Date"
    ])

if "revenue" not in st.session_state:
    st.session_state.revenue = []

if "guests" not in st.session_state:
    st.session_state.guests = pd.DataFrame(columns=[
        "Name", "Phone", "Email", "ID Proof", "Address", "Total Bookings"
    ])

if "reviews" not in st.session_state:
    st.session_state.reviews = pd.DataFrame(columns=[
        "Guest Name", "Room No", "Rating", "Review", "Date"
    ])

if "maintenance" not in st.session_state:
    st.session_state.maintenance = pd.DataFrame(columns=[
        "Room No", "Issue", "Status", "Reported Date", "Resolved Date"
    ])

if "booking_counter" not in st.session_state:
    st.session_state.booking_counter = 1000

# --- Sidebar Navigation ---
menu = st.sidebar.radio("Navigation", [
    "🏡 Dashboard", "🛏 Book Room", "💰 Payments", "🧾 Generate Invoice",
    "📈 Revenue Stats", "🗓 Availability Calendar", "👥 Guest Management",
    "⭐ Reviews", "🔧 Maintenance", "🏠 Room Management", "📊 Analytics"
])

# --- Dashboard ---
if menu == "🏡 Dashboard":
    st.subheader("📊 Overview")
    
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Total Rooms", len(st.session_state.rooms))
    with col2:
        st.metric("Booked Rooms", sum(st.session_state.rooms["Status"] == "Booked"))
    with col3:
        st.metric("Available Rooms", sum(st.session_state.rooms["Status"] == "Available"))
    with col4:
        if st.session_state.revenue:
            st.metric("Total Revenue", f"₹{sum(st.session_state.revenue):,.0f}")
        else:
            st.metric("Total Revenue", "₹0")

    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("### 🧾 Room Status")
        st.dataframe(st.session_state.rooms, width="stretch")

    with col2:
        st.markdown("### 📅 Today's Check-ins")
        today = datetime.now().date()
        if not st.session_state.bookings.empty:
            todays_checkins = st.session_state.bookings[
                pd.to_datetime(st.session_state.bookings["Check-in"]).dt.date == today
            ]
            if not todays_checkins.empty:
                st.dataframe(todays_checkins[["Guest Name", "Room No", "Check-in"]], width="stretch")
            else:
                st.info("No check-ins today")
        else:
            st.info("No bookings yet")

    st.markdown("### 🧍 Current Bookings")
    if not st.session_state.bookings.empty:
        st.dataframe(st.session_state.bookings, width="stretch")
    else:
        st.info("No bookings yet")

# --- Room Booking ---
elif menu == "🛏 Book Room":
    st.subheader("🛎 Room Reservation")

    available_rooms = st.session_state.rooms[st.session_state.rooms["Status"] == "Available"]
    if available_rooms.empty:
        st.warning("No rooms available right now.")
    else:
        col1, col2 = st.columns(2)
        
        with col1:
            name = st.text_input("Guest Name*", key="booking_name")
            phone = st.text_input("Phone Number*", key="booking_phone")
            email = st.text_input("Email Address*", key="booking_email")
            id_proof = st.text_input("ID Proof Number (Aadhar/Passport)", key="booking_id_proof")
        
        with col2:
            room_type = st.selectbox("Filter by Room Type", ["All"] + list(available_rooms["Type"].unique()), key="booking_room_type")
            if room_type != "All":
                filtered_rooms = available_rooms[available_rooms["Type"] == room_type]
            else:
                filtered_rooms = available_rooms
            
            room = st.selectbox("Select Room", filtered_rooms["Room No"], key="booking_room_select")
            checkin = st.date_input("Check-In Date", datetime.now().date(), key="booking_checkin")
            checkout = st.date_input("Check-Out Date", datetime.now().date() + timedelta(days=1), key="booking_checkout")
        
        special_requests = st.text_area("Special Requests (Optional)", placeholder="e.g., Early check-in, extra pillows, etc.", key="booking_special_requests")
        
        # Display room details
        selected_room = st.session_state.rooms[st.session_state.rooms["Room No"] == room].iloc[0]
        st.info(f"*Room Details:* {selected_room['Type']} | Floor {selected_room['Floor']} | Amenities: {selected_room['Amenities']}")

        if checkout <= checkin:
            st.error("❌ Check-out date must be after check-in date.")
        else:
            days = (checkout - checkin).days
            price = selected_room["Price"]
            total = price * days
            st.write(f"💵 *Price per night:* ₹{price}")
            st.write(f"💵 *Total Amount ({days} nights):* ₹{total}")

            if st.button("Confirm Booking", type="primary", key="booking_confirm"):
                if not name or not phone or not email:
                    st.error("Please fill all required fields (*)")
                else:
                    booking_id = f"BK{st.session_state.booking_counter}"
                    st.session_state.booking_counter += 1
                    
                    st.session_state.rooms.loc[st.session_state.rooms["Room No"] == room, "Status"] = "Booked"
                    new_booking = {
                        "Booking ID": booking_id,
                        "Guest Name": name,
                        "Phone": phone,
                        "Email": email,
                        "Room No": room,
                        "Check-in": checkin,
                        "Check-out": checkout,
                        "Total Amount": total,
                        "Payment Status": "Pending",
                        "Special Requests": special_requests,
                        "Booking Date": datetime.now().date()
                    }
                    st.session_state.bookings = pd.concat([st.session_state.bookings, pd.DataFrame([new_booking])], ignore_index=True)
                    
                    # Add to guest database
                    if name not in st.session_state.guests["Name"].values:
                        new_guest = {
                            "Name": name,
                            "Phone": phone,
                            "Email": email,
                            "ID Proof": id_proof,
                            "Address": "",
                            "Total Bookings": 1
                        }
                        st.session_state.guests = pd.concat([st.session_state.guests, pd.DataFrame([new_guest])], ignore_index=True)
                    else:
                        st.session_state.guests.loc[st.session_state.guests["Name"] == name, "Total Bookings"] += 1
                    
                    st.success(f"✅ Booking confirmed! Booking ID: {booking_id}")
                    st.balloons()

# --- Payments ---
elif menu == "💰 Payments":
    st.subheader("💳 Manage Payments")

    pending = st.session_state.bookings[st.session_state.bookings["Payment Status"] == "Pending"]
    if pending.empty:
        st.info("No pending payments.")
    else:
        booking_id = st.selectbox("Select Booking ID", pending["Booking ID"], key="payment_booking_id")
        booking_data = pending[pending["Booking ID"] == booking_id].iloc[0]
        
        col1, col2 = st.columns(2)
        with col1:
            st.write(f"*Guest Name:* {booking_data['Guest Name']}")
            st.write(f"*Room No:* {booking_data['Room No']}")
            st.write(f"*Check-in:* {booking_data['Check-in']}")
        with col2:
            st.write(f"*Check-out:* {booking_data['Check-out']}")
            st.write(f"*Amount Due:* ₹{booking_data['Total Amount']}")
        
        payment_method = st.selectbox("Payment Method", ["Cash", "Card", "UPI", "Net Banking"], key="payment_method")

        if st.button("Mark as Paid", type="primary", key="payment_mark_paid"):
            st.session_state.bookings.loc[st.session_state.bookings["Booking ID"] == booking_id, "Payment Status"] = "Paid"
            st.session_state.revenue.append(booking_data['Total Amount'])
            st.success(f"✅ Payment received from {booking_data['Guest Name']} via {payment_method}.")
            st.rerun()

# --- Invoice Generation ---
elif menu == "🧾 Generate Invoice":
    st.subheader("🧾 Generate PDF Invoice")

    paid = st.session_state.bookings[st.session_state.bookings["Payment Status"] == "Paid"]
    if paid.empty:
        st.info("No completed bookings for invoice generation.")
    else:
        booking_id = st.selectbox("Select Booking ID", paid["Booking ID"], key="invoice_booking_id")
        data = paid[paid["Booking ID"] == booking_id].iloc[0]
        
        st.write("### Invoice Preview")
        col1, col2 = st.columns(2)
        with col1:
            st.write(f"*Booking ID:* {data['Booking ID']}")
            st.write(f"*Guest Name:* {data['Guest Name']}")
            st.write(f"*Phone:* {data['Phone']}")
            st.write(f"*Email:* {data['Email']}")
        with col2:
            st.write(f"*Room Number:* {data['Room No']}")
            st.write(f"*Check-in:* {data['Check-in']}")
            st.write(f"*Check-out:* {data['Check-out']}")
            st.write(f"*Total Amount:* ₹{data['Total Amount']}")

        if st.button("Generate Invoice PDF", key="invoice_generate"):
            buffer = BytesIO()
            c = canvas.Canvas(buffer, pagesize=letter)
            c.setFont("Helvetica-Bold", 20)
            c.drawString(200, 750, "HOTEL INVOICE")
            c.line(50, 740, 550, 740)
            
            c.setFont("Helvetica-Bold", 12)
            c.drawString(50, 710, f"Booking ID: {data['Booking ID']}")
            c.drawString(50, 690, f"Invoice Date: {datetime.now().strftime('%Y-%m-%d')}")
            
            c.setFont("Helvetica-Bold", 14)
            c.drawString(50, 660, "Guest Details:")
            c.setFont("Helvetica", 12)
            c.drawString(50, 640, f"Name: {data['Guest Name']}")
            c.drawString(50, 620, f"Phone: {data['Phone']}")
            c.drawString(50, 600, f"Email: {data['Email']}")
            
            c.setFont("Helvetica-Bold", 14)
            c.drawString(50, 570, "Booking Details:")
            c.setFont("Helvetica", 12)
            c.drawString(50, 550, f"Room Number: {data['Room No']}")
            c.drawString(50, 530, f"Check-in Date: {data['Check-in']}")
            c.drawString(50, 510, f"Check-out Date: {data['Check-out']}")
            
            c.line(50, 490, 550, 490)
            c.setFont("Helvetica-Bold", 14)
            c.drawString(50, 470, f"Total Amount: ₹{data['Total Amount']}")
            c.drawString(50, 450, f"Payment Status: {data['Payment Status']}")
            
            c.setFont("Helvetica-Oblique", 10)
            c.drawString(50, 100, "Thank you for choosing our hotel!")
            c.drawString(50, 85, "We hope to see you again soon.")
            
            c.showPage()
            c.save()

            st.download_button(
                label="⬇ Download Invoice PDF",
                data=buffer.getvalue(),
                file_name=f"Invoice_{data['Booking ID']}.pdf",
                mime="application/pdf",
                key="invoice_download"
            )

# --- Revenue Dashboard ---
elif menu == "📈 Revenue Stats":
    st.subheader("📊 Hotel Revenue Dashboard")

    if not st.session_state.revenue:
        st.info("No revenue data available yet.")
    else:
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Total Revenue (₹)", f"{sum(st.session_state.revenue):,.0f}")
        with col2:
            st.metric("Total Bookings", len(st.session_state.revenue))
        with col3:
            st.metric("Average Booking Value", f"₹{sum(st.session_state.revenue)/len(st.session_state.revenue):,.0f}")
        
        df = pd.DataFrame({"Amount": st.session_state.revenue})
        st.bar_chart(df["Amount"])
        
        # Revenue breakdown by room type
        if not st.session_state.bookings.empty:
            paid_bookings = st.session_state.bookings[st.session_state.bookings["Payment Status"] == "Paid"]
            if not paid_bookings.empty:
                revenue_by_room = paid_bookings.merge(
                    st.session_state.rooms[["Room No", "Type"]], 
                    on="Room No"
                )
                room_type_revenue = revenue_by_room.groupby("Type")["Total Amount"].sum().reset_index()
                
                fig = px.pie(room_type_revenue, values="Total Amount", names="Type", 
                           title="Revenue by Room Type")
                st.plotly_chart(fig, use_container_width=True)

# --- Room Availability Calendar ---
elif menu == "🗓 Availability Calendar":
    st.subheader("📅 Room Availability Calendar")

    if st.session_state.bookings.empty:
        st.info("No bookings available yet.")
    else:
        df = st.session_state.bookings.copy()
        df["Check-in"] = pd.to_datetime(df["Check-in"])
        df["Check-out"] = pd.to_datetime(df["Check-out"])

        fig = px.timeline(
            df,
            x_start="Check-in",
            x_end="Check-out",
            y="Room No",
            color="Guest Name",
            title="Room Booking Schedule",
            hover_data=["Booking ID", "Payment Status"]
        )
        fig.update_yaxes(autorange="reversed")
        fig.update_layout(height=500, title_font_size=18)
        st.plotly_chart(fig, use_container_width=True)

# --- Guest Management ---
elif menu == "👥 Guest Management":
    st.subheader("👥 Guest Database")
    
    if st.session_state.guests.empty:
        st.info("No guest data available yet.")
    else:
        st.dataframe(st.session_state.guests, width="stretch")
        
        st.markdown("### Search Guest")
        search_name = st.text_input("Enter guest name to search", key="guest_search")
        if search_name:
            results = st.session_state.guests[
                st.session_state.guests["Name"].str.contains(search_name, case=False, na=False)
            ]
            if not results.empty:
                st.dataframe(results, width="stretch")
                
                # Show booking history
                guest_bookings = st.session_state.bookings[
                    st.session_state.bookings["Guest Name"].isin(results["Name"])
                ]
                if not guest_bookings.empty:
                    st.markdown("### Booking History")
                    st.dataframe(guest_bookings, width="stretch")
            else:
                st.warning("No guests found")

# --- Reviews ---
elif menu == "⭐ Reviews":
    st.subheader("⭐ Guest Reviews & Ratings")
    
    tab1, tab2 = st.tabs(["View Reviews", "Add Review"])
    
    with tab1:
        if st.session_state.reviews.empty:
            st.info("No reviews yet.")
        else:
            avg_rating = st.session_state.reviews["Rating"].mean()
            col1, col2 = st.columns(2)
            with col1:
                st.metric("Average Rating", f"{avg_rating:.1f} ⭐")
            with col2:
                st.metric("Total Reviews", len(st.session_state.reviews))
            
            st.dataframe(st.session_state.reviews, width="stretch")
    
    with tab2:
        completed = st.session_state.bookings[st.session_state.bookings["Payment Status"] == "Paid"]
        if completed.empty:
            st.info("No completed bookings to review.")
        else:
            guest = st.selectbox("Select Your Name", completed["Guest Name"].unique(), key="review_guest")
            guest_rooms = completed[completed["Guest Name"] == guest]["Room No"].values
            room = st.selectbox("Room Number", guest_rooms, key="review_room")
            rating = st.slider("Rating", 1, 5, 5, key="review_rating")
            review = st.text_area("Your Review", key="review_text")
            
            if st.button("Submit Review", key="review_submit"):
                new_review = {
                    "Guest Name": guest,
                    "Room No": room,
                    "Rating": rating,
                    "Review": review,
                    "Date": datetime.now().date()
                }
                st.session_state.reviews = pd.concat([
                    st.session_state.reviews, 
                    pd.DataFrame([new_review])
                ], ignore_index=True)
                st.success("✅ Review submitted successfully!")

# --- Maintenance ---
elif menu == "🔧 Maintenance":
    st.subheader("🔧 Room Maintenance Tracking")
    
    tab1, tab2 = st.tabs(["Active Issues", "Report Issue"])
    
    with tab1:
        if st.session_state.maintenance.empty:
            st.info("No maintenance issues reported.")
        else:
            active = st.session_state.maintenance[st.session_state.maintenance["Status"] != "Resolved"]
            if not active.empty:
                st.dataframe(active, width="stretch")
                
                issue_idx = st.selectbox("Select Issue to Resolve", active.index, key="maintenance_resolve_select")
                if st.button("Mark as Resolved", key="maintenance_resolve_btn"):
                    st.session_state.maintenance.loc[issue_idx, "Status"] = "Resolved"
                    st.session_state.maintenance.loc[issue_idx, "Resolved Date"] = datetime.now().date()
                    room_no = st.session_state.maintenance.loc[issue_idx, "Room No"]
                    st.session_state.rooms.loc[st.session_state.rooms["Room No"] == room_no, "Status"] = "Available"
                    st.success("✅ Issue marked as resolved!")
                    st.rerun()
            else:
                st.success("All issues resolved!")
    
    with tab2:
        room = st.selectbox("Room Number", st.session_state.rooms["Room No"], key="maintenance_room")
        issue = st.text_area("Describe the Issue", key="maintenance_issue")
        
        if st.button("Report Issue", key="maintenance_report"):
            if issue:
                new_issue = {
                    "Room No": room,
                    "Issue": issue,
                    "Status": "Pending",
                    "Reported Date": datetime.now().date(),
                    "Resolved Date": None
                }
                st.session_state.maintenance = pd.concat([
                    st.session_state.maintenance,
                    pd.DataFrame([new_issue])
                ], ignore_index=True)
                st.session_state.rooms.loc[st.session_state.rooms["Room No"] == room, "Status"] = "Maintenance"
                st.success("✅ Maintenance issue reported!")
            else:
                st.error("Please describe the issue")

# --- Room Management ---
elif menu == "🏠 Room Management":
    st.subheader("🏠 Room Management")
    
    tab1, tab2 = st.tabs(["Manage Rooms", "Add New Room"])
    
    with tab1:
        st.dataframe(st.session_state.rooms, width="stretch")
        
        room_to_edit = st.selectbox("Select Room to Edit", st.session_state.rooms["Room No"], key="room_edit_select")
        room_data = st.session_state.rooms[st.session_state.rooms["Room No"] == room_to_edit].iloc[0]
        
        col1, col2 = st.columns(2)
        with col1:
            new_price = st.number_input("Price", value=int(room_data["Price"]), min_value=0, key="room_edit_price")
            new_status = st.selectbox("Status", ["Available", "Booked", "Maintenance"], 
                                     index=["Available", "Booked", "Maintenance"].index(room_data["Status"]),
                                     key="room_edit_status")
        with col2:
            new_amenities = st.text_input("Amenities", value=room_data["Amenities"], key="room_edit_amenities")
        
        if st.button("Update Room", key="room_update_btn"):
            st.session_state.rooms.loc[st.session_state.rooms["Room No"] == room_to_edit, "Price"] = new_price
            st.session_state.rooms.loc[st.session_state.rooms["Room No"] == room_to_edit, "Status"] = new_status
            st.session_state.rooms.loc[st.session_state.rooms["Room No"] == room_to_edit, "Amenities"] = new_amenities
            st.success("✅ Room updated successfully!")
    
    with tab2:
        col1, col2 = st.columns(2)
        with col1:
            room_no = st.number_input("Room Number", min_value=100, step=1, key="room_add_number")
            room_type = st.selectbox("Room Type", ["Single", "Double", "Suite", "Deluxe"], key="room_add_type")
            floor = st.number_input("Floor", min_value=1, max_value=10, value=1, key="room_add_floor")
        with col2:
            price = st.number_input("Price per Night", min_value=1000, step=500, value=2000, key="room_add_price")
            amenities = st.text_input("Amenities", value="WiFi, TV", key="room_add_amenities")
        
        if st.button("Add Room", key="room_add_btn"):
            if room_no not in st.session_state.rooms["Room No"].values:
                new_room = {
                    "Room No": room_no,
                    "Type": room_type,
                    "Status": "Available",
                    "Price": price,
                    "Floor": floor,
                    "Amenities": amenities
                }
                st.session_state.rooms = pd.concat([
                    st.session_state.rooms,
                    pd.DataFrame([new_room])
                ], ignore_index=True)
                st.success(f"✅ Room {room_no} added successfully!")
            else:
                st.error("Room number already exists!")

# --- Analytics ---
elif menu == "📊 Analytics":
    st.subheader("📊 Advanced Analytics")
    
    if st.session_state.bookings.empty:
        st.info("No data available for analytics.")
    else:
        # Occupancy rate
        total_rooms = len(st.session_state.rooms)
        booked_rooms = sum(st.session_state.rooms["Status"] == "Booked")
        occupancy_rate = (booked_rooms / total_rooms) * 100
        
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Occupancy Rate", f"{occupancy_rate:.1f}%")
        with col2:
            if not st.session_state.reviews.empty:
                st.metric("Avg Rating", f"{st.session_state.reviews['Rating'].mean():.1f}⭐")
            else:
                st.metric("Avg Rating", "N/A")
        with col3:
            st.metric("Total Guests", len(st.session_state.guests))
        
        # Booking trends
        if len(st.session_state.bookings) > 0:
            bookings_df = st.session_state.bookings.copy()
            bookings_df["Booking Date"] = pd.to_datetime(bookings_df["Booking Date"])
            bookings_by_date = bookings_df.groupby(bookings_df["Booking Date"].dt.date).size().reset_index()
            bookings_by_date.columns = ["Date", "Bookings"]
            
            fig = px.line(bookings_by_date, x="Date", y="Bookings", title="Booking Trends")
            st.plotly_chart(fig, use_container_width=True)
        
        # Room type popularity
        if not st.session_state.bookings.empty:
            room_popularity = st.session_state.bookings.merge(
                st.session_state.rooms[["Room No", "Type"]], 
                on="Room No"
            )["Type"].value_counts().reset_index()
            room_popularity.columns = ["Room Type", "Bookings"]
            
            fig = px.bar(room_popularity, x="Room Type", y="Bookings", title="Room Type Popularity")
            st.plotly_chart(fig, use_container_width=True)