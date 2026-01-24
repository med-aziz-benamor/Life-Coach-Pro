"""
Interactive Dashboard Module
Generates Plotly visualizations for nutrition data analysis
"""

import plotly
import plotly.graph_objs as go
import plotly.express as px
from plotly.subplots import make_subplots
import pandas as pd
import numpy as np
import json

def create_cluster_distribution_chart(df, kmeans_model=None):
    """
    Create interactive pie chart showing user distribution across clusters
    """
    # Get cluster assignments
    cluster_counts = df.groupby('Cluster').size().reset_index(name='Count')
    
    # Define cluster names
    cluster_names = {
        0: 'Weight Loss Focus',
        1: 'Muscle Building',
        2: 'Maintenance',
        3: 'Athletic Performance'
    }
    
    cluster_counts['Cluster_Name'] = cluster_counts['Cluster'].map(cluster_names)
    
    fig = go.Figure(data=[go.Pie(
        labels=cluster_counts['Cluster_Name'],
        values=cluster_counts['Count'],
        hole=0.4,
        marker=dict(
            colors=['#667eea', '#764ba2', '#f093fb', '#4facfe'],
            line=dict(color='white', width=2)
        ),
        textposition='inside',
        textinfo='label+percent',
        hovertemplate='<b>%{label}</b><br>Users: %{value}<br>%{percent}<extra></extra>'
    )])
    
    fig.update_layout(
        title={
            'text': '👥 User Distribution by Fitness Goal',
            'x': 0.5,
            'xanchor': 'center',
            'font': {'size': 20, 'family': 'Arial, sans-serif'}
        },
        showlegend=True,
        height=400,
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        font=dict(size=14)
    )
    
    return json.dumps(fig, cls=plotly.utils.PlotlyJSONEncoder)

def create_nutrition_distribution_chart(df):
    """
    Create box plots showing distribution of nutritional targets
    """
    fig = make_subplots(
        rows=2, cols=2,
        subplot_titles=('Daily Calories', 'Protein (g)', 'Carbohydrates (g)', 'Fat (g)'),
        vertical_spacing=0.15,
        horizontal_spacing=0.12
    )
    
    # Calories
    fig.add_trace(
        go.Box(y=df['Daily Calorie Target'], name='Calories',
               marker_color='#667eea', showlegend=False),
        row=1, col=1
    )
    
    # Protein
    fig.add_trace(
        go.Box(y=df['Protein'], name='Protein',
               marker_color='#764ba2', showlegend=False),
        row=1, col=2
    )
    
    # Carbs
    fig.add_trace(
        go.Box(y=df['Carbohydrates'], name='Carbs',
               marker_color='#f093fb', showlegend=False),
        row=2, col=1
    )
    
    # Fat
    fig.add_trace(
        go.Box(y=df['Fat'], name='Fat',
               marker_color='#4facfe', showlegend=False),
        row=2, col=2
    )
    
    fig.update_layout(
        title={
            'text': '📊 Nutrition Target Distributions',
            'x': 0.5,
            'xanchor': 'center',
            'font': {'size': 20, 'family': 'Arial, sans-serif'}
        },
        height=600,
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='white',
        showlegend=False
    )
    
    return json.dumps(fig, cls=plotly.utils.PlotlyJSONEncoder)

def create_age_vs_calories_scatter(df):
    """
    Create scatter plot of Age vs Calories colored by cluster
    """
    cluster_names = {
        0: 'Weight Loss',
        1: 'Muscle Building',
        2: 'Maintenance',
        3: 'Athletic'
    }
    
    df_plot = df.copy()
    df_plot['Cluster_Name'] = df_plot['Cluster'].map(cluster_names)
    
    fig = px.scatter(
        df_plot,
        x='Age',
        y='Daily Calorie Target',
        color='Cluster_Name',
        size='Weight',
        hover_data=['Height', 'Gender', 'Activity Level'],
        color_discrete_sequence=['#667eea', '#764ba2', '#f093fb', '#4facfe'],
        opacity=0.7
    )
    
    fig.update_layout(
        title={
            'text': '🎯 Age vs Calorie Targets by Goal',
            'x': 0.5,
            'xanchor': 'center',
            'font': {'size': 20, 'family': 'Arial, sans-serif'}
        },
        xaxis_title='Age (years)',
        yaxis_title='Daily Calorie Target',
        height=500,
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='white',
        legend=dict(
            title='Fitness Goal',
            orientation='h',
            yanchor='bottom',
            y=1.02,
            xanchor='right',
            x=1
        )
    )
    
    return json.dumps(fig, cls=plotly.utils.PlotlyJSONEncoder)

def create_macro_distribution_by_goal(df):
    """
    Create stacked bar chart showing average macro distribution by goal
    """
    avg_macros = df.groupby('Cluster')[['Protein', 'Carbohydrates', 'Fat']].mean().reset_index()
    
    cluster_names = {
        0: 'Weight Loss',
        1: 'Muscle Building',
        2: 'Maintenance',
        3: 'Athletic'
    }
    avg_macros['Goal'] = avg_macros['Cluster'].map(cluster_names)
    
    fig = go.Figure()
    
    fig.add_trace(go.Bar(
        name='Protein',
        x=avg_macros['Goal'],
        y=avg_macros['Protein'],
        marker_color='#667eea',
        text=avg_macros['Protein'].round(1),
        textposition='inside',
        textfont=dict(color='white', size=12)
    ))
    
    fig.add_trace(go.Bar(
        name='Carbohydrates',
        x=avg_macros['Goal'],
        y=avg_macros['Carbohydrates'],
        marker_color='#764ba2',
        text=avg_macros['Carbohydrates'].round(1),
        textposition='inside',
        textfont=dict(color='white', size=12)
    ))
    
    fig.add_trace(go.Bar(
        name='Fat',
        x=avg_macros['Goal'],
        y=avg_macros['Fat'],
        marker_color='#f093fb',
        text=avg_macros['Fat'].round(1),
        textposition='inside',
        textfont=dict(color='white', size=12)
    ))
    
    fig.update_layout(
        title={
            'text': '🍽️ Average Macronutrient Distribution by Goal',
            'x': 0.5,
            'xanchor': 'center',
            'font': {'size': 20, 'family': 'Arial, sans-serif'}
        },
        xaxis_title='Fitness Goal',
        yaxis_title='Grams per Day',
        barmode='group',
        height=450,
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='white',
        legend=dict(
            orientation='h',
            yanchor='bottom',
            y=1.02,
            xanchor='right',
            x=1
        )
    )
    
    return json.dumps(fig, cls=plotly.utils.PlotlyJSONEncoder)

def create_bmi_distribution(df):
    """
    Create histogram of BMI distribution with healthy range highlighted
    """
    # Calculate BMI
    df_plot = df.copy()
    df_plot['BMI'] = df_plot['Weight'] / ((df_plot['Height'] / 100) ** 2)
    
    fig = go.Figure()
    
    fig.add_trace(go.Histogram(
        x=df_plot['BMI'],
        nbinsx=30,
        marker_color='#667eea',
        opacity=0.7,
        name='Users',
        hovertemplate='BMI: %{x:.1f}<br>Count: %{y}<extra></extra>'
    ))
    
    # Add healthy BMI range (18.5-24.9)
    fig.add_vrect(
        x0=18.5, x1=24.9,
        fillcolor='green', opacity=0.1,
        layer='below', line_width=0,
        annotation_text='Healthy Range',
        annotation_position='top left'
    )
    
    fig.update_layout(
        title={
            'text': '⚖️ BMI Distribution Across Users',
            'x': 0.5,
            'xanchor': 'center',
            'font': {'size': 20, 'family': 'Arial, sans-serif'}
        },
        xaxis_title='BMI (Body Mass Index)',
        yaxis_title='Number of Users',
        height=400,
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='white',
        showlegend=False
    )
    
    return json.dumps(fig, cls=plotly.utils.PlotlyJSONEncoder)

def create_activity_level_breakdown(df):
    """
    Create sunburst chart showing activity level breakdown by gender and goal
    """
    # Prepare data
    activity_data = df.groupby(['Gender', 'Activity Level', 'Cluster']).size().reset_index(name='Count')
    
    cluster_names = {
        0: 'Weight Loss',
        1: 'Muscle Building',
        2: 'Maintenance',
        3: 'Athletic'
    }
    activity_data['Goal'] = activity_data['Cluster'].map(cluster_names)
    
    fig = px.sunburst(
        activity_data,
        path=['Gender', 'Activity Level', 'Goal'],
        values='Count',
        color='Activity Level',
        color_discrete_sequence=px.colors.sequential.Purples
    )
    
    fig.update_layout(
        title={
            'text': '🏃 Activity Level Breakdown',
            'x': 0.5,
            'xanchor': 'center',
            'font': {'size': 20, 'family': 'Arial, sans-serif'}
        },
        height=500,
        paper_bgcolor='rgba(0,0,0,0)'
    )
    
    return json.dumps(fig, cls=plotly.utils.PlotlyJSONEncoder)

def create_gender_comparison(df):
    """
    Create violin plot comparing calorie targets by gender
    """
    fig = go.Figure()
    
    for gender in df['Gender'].unique():
        gender_data = df[df['Gender'] == gender]
        
        fig.add_trace(go.Violin(
            y=gender_data['Daily Calorie Target'],
            x=[gender] * len(gender_data),
            name=gender,
            box_visible=True,
            meanline_visible=True,
            marker_color='#667eea' if gender == 'Male' else '#f093fb',
            opacity=0.7
        ))
    
    fig.update_layout(
        title={
            'text': '⚡ Calorie Target Comparison by Gender',
            'x': 0.5,
            'xanchor': 'center',
            'font': {'size': 20, 'family': 'Arial, sans-serif'}
        },
        yaxis_title='Daily Calorie Target',
        xaxis_title='Gender',
        height=450,
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='white',
        showlegend=False
    )
    
    return json.dumps(fig, cls=plotly.utils.PlotlyJSONEncoder)

def create_goal_distribution(df):
    """
    Create horizontal bar chart of fitness goals
    """
    goal_counts = df['Fitness Goal'].value_counts().reset_index()
    goal_counts.columns = ['Goal', 'Count']
    
    fig = go.Figure(go.Bar(
        y=goal_counts['Goal'],
        x=goal_counts['Count'],
        orientation='h',
        marker=dict(
            color=goal_counts['Count'],
            colorscale=[[0, '#667eea'], [0.5, '#764ba2'], [1, '#f093fb']],
            showscale=False
        ),
        text=goal_counts['Count'],
        textposition='outside',
        hovertemplate='<b>%{y}</b><br>Users: %{x}<extra></extra>'
    ))
    
    fig.update_layout(
        title={
            'text': '🎯 Fitness Goals Distribution',
            'x': 0.5,
            'xanchor': 'center',
            'font': {'size': 20, 'family': 'Arial, sans-serif'}
        },
        xaxis_title='Number of Users',
        yaxis_title='',
        height=400,
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='white'
    )
    
    return json.dumps(fig, cls=plotly.utils.PlotlyJSONEncoder)
