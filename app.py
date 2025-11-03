from flask import Flask, render_template, request
import pandas as pd
import plotly.express as px
import plotly.io as pio

# Flask App setup
app = Flask(__name__)
pio.templates.default = "plotly_dark"  # Enable dark mode for all charts

# ---------- Load and clean ----------
def load_data():
    df = pd.read_csv("data/restaurants.csv")
    df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]

    # Rename key columns based on your dataset
    df.rename(columns={
        "rating_(out_of_5)": "rating",
        "avg_cost_(two_people)": "avg_cost",
        "cuisines_type": "cuisine"
    }, inplace=True)

    # Convert numeric columns
    df["rating"] = pd.to_numeric(df["rating"], errors="coerce")
    df["avg_cost"] = pd.to_numeric(df["avg_cost"], errors="coerce")

    # Remove duplicates & missing values
    df = df.dropna(subset=["rating", "avg_cost"])
    df = df.drop_duplicates()

    # Clean restaurant names (remove weird symbols)
    if "restaurant_name" in df.columns:
        df["restaurant_name"] = df["restaurant_name"].astype(str).str.encode("ascii", "ignore").str.decode("ascii")

    return df

df = load_data()

# ---------- Visualization Functions ----------
def top_restaurants(df, n=10):
    """Horizontal bar chart for top rated restaurants"""
    top = df.sort_values("rating", ascending=False).head(n)
    fig = px.bar(
        top,
        y="restaurant_name",
        x="rating",
        orientation="h",
        title=f"Top {n} Rated Restaurants",
        color="rating",
        color_continuous_scale="Teal",
        text="rating"
    )
    fig.update_traces(texttemplate="%{text:.1f}", textposition="outside")
    fig.update_layout(
        yaxis=dict(categoryorder="total ascending"),
        height=500,
        margin=dict(l=200, r=30, t=80, b=30),
        font=dict(color="#FFFFFF", size=12),
        title_font=dict(size=20, color="#00bcd4")
    )
    return pio.to_html(fig, full_html=False, include_plotlyjs="cdn")


def cuisine_popularity(df):
    """Pie chart showing most common cuisines"""
    counts = df["cuisine"].value_counts().nlargest(8).reset_index()
    counts.columns = ["cuisine", "count"]
    fig = px.pie(
        counts,
        values="count",
        names="cuisine",
        title="Most Popular Cuisines",
        hole=0.45,
        color_discrete_sequence=px.colors.sequential.Teal
    )
    fig.update_traces(textinfo="percent+label", pull=[0.05]*len(counts))
    fig.update_layout(title_font=dict(size=20, color="#00bcd4"))
    return pio.to_html(fig, full_html=False, include_plotlyjs=False)


def cost_vs_rating(df):
    """Scatter plot showing cost vs rating"""
    fig = px.scatter(
        df,
        x="avg_cost",
        y="rating",
        color="rating",
        hover_data=["restaurant_name", "cuisine"],
        title="Cost vs Rating — Find Value for Money",
        color_continuous_scale="Teal",
        size_max=10
    )
    fig.update_layout(
        height=500,
        font=dict(color="#FFFFFF"),
        title_font=dict(size=20, color="#00bcd4")
    )
    return pio.to_html(fig, full_html=False, include_plotlyjs=False)


def online_order_split(df):
    """Pie chart for online vs offline ordering availability"""
    if "online_order" in df.columns:
        split = df["online_order"].value_counts().reset_index()
        split.columns = ["Order Type", "Count"]
        fig = px.pie(
            split,
            values="Count",
            names="Order Type",
            title="Online vs Offline Availability",
            hole=0.45,
            color_discrete_sequence=px.colors.sequential.Teal
        )
        fig.update_traces(textinfo="percent+label", pull=[0.05]*len(split))
        fig.update_layout(title_font=dict(size=20, color="#00bcd4"))
        return pio.to_html(fig, full_html=False, include_plotlyjs=False)
    return ""


# ---------- Simple Recommendation Engine ----------
def recommend(df, budget, mood):
    """Filter restaurants based on user preferences"""
    # Budget filter
    if budget == "low":
        subset = df[df["avg_cost"] <= df["avg_cost"].median()]
    elif budget == "high":
        subset = df[df["avg_cost"] > df["avg_cost"].median()]
    else:
        subset = df

    # Mood / Occasion filter
    if mood == "friends":
        subset = subset[subset["cuisine"].str.contains("Bar|Cafe|Fast", case=False, na=False)]
    elif mood == "family":
        subset = subset[subset["cuisine"].str.contains("Indian|Buffet|Casual", case=False, na=False)]
    elif mood == "date":
        subset = subset[subset["cuisine"].str.contains("Italian|Fine", case=False, na=False)]

    subset = subset.sort_values("rating", ascending=False).head(5)
    return subset


# ---------- Routes ----------
@app.route("/", methods=["GET", "POST"])
def index():
    budget = request.form.get("budget", "medium")
    mood = request.form.get("mood", "all")

    # Generate charts
    chart1 = top_restaurants(df)
    chart2 = cuisine_popularity(df)
    chart3 = cost_vs_rating(df)
    chart4 = online_order_split(df)

    # Recommendations
    recs = recommend(df, budget, mood)

    return render_template(
        "index.html",
        chart1=chart1,
        chart2=chart2,
        chart3=chart3,
        chart4=chart4,
        recommendations=recs,
        budget=budget,
        mood=mood
    )


if __name__ == "__main__":
    app.run(debug=True)
