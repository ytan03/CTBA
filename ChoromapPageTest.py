from dash import Dash, html, dcc, Input, Output
import pandas as pd
import plotly.express as px
import requests

## From the list of available FRED APIs, we chose to use the series/observations endpoint to deliver the datasets. Other endpoints used were 'category/series' and '/series' to provide the list of available datasets and the metadata of individual ones.
url = 'https://api.stlouisfed.org/fred/series/observations'

# Initializing and declaring environment variables
fred_api_key ="3b3ea0da1b763b4f4a6e8b658428dd9b"

# From Chatgpt
state_series = {
    "AL":"ALUR","AK":"AKUR","AZ":"AZUR","AR":"ARUR","CA":"CAUR","CO":"COUR",
    "CT":"CTUR","DE":"DEUR","FL":"FLUR","GA":"GAUR","HI":"HIUR","ID":"IDUR",
    "IL":"ILUR","IN":"INUR","IA":"IAUR","KS":"KSUR","KY":"KYUR","LA":"LAUR",
    "ME":"MEUR","MD":"MDUR","MA":"MAUR","MI":"MIUR","MN":"MNUR","MS":"MSUR",
    "MO":"MOUR","MT":"MTUR","NE":"NEUR","NV":"NVUR","NH":"NHUR","NJ":"NJUR",
    "NM":"NMUR","NY":"NYUR","NC":"NCUR","ND":"NDUR","OH":"OHUR","OK":"OKUR",
    "OR":"ORUR","PA":"PAUR","RI":"RIUR","SC":"SCUR","SD":"SDUR","TN":"TNUR",
    "TX":"TXUR","UT":"UTUR","VT":"VTUR","VA":"VAUR","WA":"WAUR","WV":"WVUR",
    "WI":"WIUR","WY":"WYUR","DC":"DCUR"
}

# From Chatgpt
state_names = {
    "AL":"Alabama","AK":"Alaska","AZ":"Arizona","AR":"Arkansas","CA":"California","CO":"Colorado",
    "CT":"Connecticut","DE":"Delaware","FL":"Florida","GA":"Georgia","HI":"Hawaii","ID":"Idaho",
    "IL":"Illinois","IN":"Indiana","IA":"Iowa","KS":"Kansas","KY":"Kentucky","LA":"Louisiana",
    "ME":"Maine","MD":"Maryland","MA":"Massachusetts","MI":"Michigan","MN":"Minnesota",
    "MS":"Mississippi","MO":"Missouri","MT":"Montana","NE":"Nebraska","NV":"Nevada",
    "NH":"New Hampshire","NJ":"New Jersey","NM":"New Mexico","NY":"New York",
    "NC":"North Carolina","ND":"North Dakota","OH":"Ohio","OK":"Oklahoma","OR":"Oregon",
    "PA":"Pennsylvania","RI":"Rhode Island","SC":"South Carolina","SD":"South Dakota",
    "TN":"Tennessee","TX":"Texas","UT":"Utah","VT":"Vermont","VA":"Virginia",
    "WA":"Washington","WV":"West Virginia","WI":"Wisconsin","WY":"Wyoming","DC":"District of Columbia"
}

# loop through each state and keep "abbr" for plotly to draw states on the map later
results = [] # empty life to hold state’s temporary Dataframe
for abbr, sid in state_series.items():
    params = {"series_id": sid, 
              "api_key": fred_api_key, 
              "file_type": "json"}
    response = requests.get(url, params=params)
    if response.status_code == 200:
        data = response.json().get("observations", [])
        state_df = pd.DataFrame(data)
        state_df["value"] = pd.to_numeric(state_df["value"], errors="coerce")
        state_df["date"] = pd.to_datetime(state_df["date"], errors="coerce")
        state_df["State Abbriation"] = abbr
        state_df["State"] = state_names[abbr]
        results.append(state_df[["date", "value", "State Abbriation", "State"]]) #append datframes to results
    else:
            print('Error:', response.status_code, response.text)
            
df_monthly = pd.concat(results, ignore_index=True) # take states dataframes in results put together in monthly dataframe
df_monthly = df_monthly.rename(columns={"date": "Date", "value": "Unemployment Rate"})
df_monthly["Year"] = df_monthly["Date"].dt.year # chatgpt - extracts just the year part from each

# calculate annual averages per state - chatgpt
df_year = (
    df_monthly
    .groupby(["Year", "State Abbriation", "State"], as_index=False)["Unemployment Rate"]
    .mean()
)

# Creating the dash app
app = Dash(__name__)
app.title = "US State Unemployment Rate Dashboard by Year"

default_year = int(df_year["Year"].max())


# summary card Layout - chatgpt
summary_style = {
    "border": "1px solid #e6e6e6",
    "borderRadius": "10px",
    "padding": "16px",
    "background": "white",
    "maxWidth": "600px",
    "margin": "0 auto 20px auto",
    "boxShadow": "0 2px 6px rgba(0,0,0,0.05)",
}

app.layout = html.Div(style={'padding': '20px', 'backgroundColor': "#FAF3DD"}, children=[
    html.H1("US State Unemployment Dashboard", style={'textAlign': 'center', 'color': '#013A63'}),
    html.P("Annual average unemployment by state - Source: FRED", 
           style={'textAlign': 'center'}),

    html.Div([
        dcc.Dropdown(
            id='year-dropdown',
            options=[{'label': int(year), 'value': int(year)} for year in sorted(df_year['Year'].unique())],
            value=default_year,
            clearable=False,
            style={'width': '50%'}
        )
    ], style={'textAlign': 'center', 'marginBottom': '30px'}),

    # Summary card - I used chatgpt for this part to check with the group first, you rewrite yours 
    html.Div(id="summary-box", style=summary_style),

    dcc.Graph(id='unemployment-map'),
    dcc.Graph(id='top-bottom-bar'),

    html.Div([
        html.A("FRED release: State Employment and Unemployment",
               href="https://fred.stlouisfed.org/release?rid=112",
               target="_blank",
               style={'textAlign': 'center', 'display': 'block', 'marginTop': '20px'})
    ])
])


# Callback - update map, bars, and summary card

@app.callback(
    Output('unemployment-map', 'figure'),
    Output('top-bottom-bar', 'figure'),
    Output('summary-box', 'children'),
    Input('year-dropdown', 'value')
)
def update_dashboard(selected_year):
    # filter to selected year
    filtered_df = df_year[df_year["Year"] == selected_year]

    # choropleth by state
    map_fig = px.choropleth(
        filtered_df,
        locations="State Abbriation",
        locationmode="USA-states",
        color="Unemployment Rate",
        hover_name="State",
        scope="usa",
        color_continuous_scale="viridis",
        title=f"Average Unemployment Rate by State in {selected_year}"
    )
    map_fig.update_layout(margin=dict(l=0, r=0, t=40, b=0))

    # top and bottom five states
    top_bottom = pd.concat([
        filtered_df.nlargest(5, "Unemployment Rate"),
        filtered_df.nsmallest(5, "Unemployment Rate")
    ])

    bar_fig = px.bar(
        top_bottom.sort_values("Unemployment Rate"),
        x="Unemployment Rate",
        y="State",
        orientation='h',
        color="Unemployment Rate",
        title=f"Top and Bottom States - {selected_year}",
        color_continuous_scale="BrBG"
    )
    bar_fig.update_layout(yaxis={'categoryorder': 'total ascending'})

    # summary: highest unemployment state
    highest = filtered_df.loc[filtered_df["Unemployment Rate"].idxmax()]
    summary_layout = [
        html.H2("Summary"),
        html.P(f"Year selected: {selected_year}"),
        html.P(f"Highest unemployment: {highest['State']} at {highest['Unemployment Rate']:.2f}%")
    ]

    return map_fig, bar_fig, summary_layout

# Run Server
if __name__ == '__main__':
    app.run(debug=True)
