"""
Progress Tracker Module
Simulates longitudinal data and provides time-series analysis with trend predictions
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import plotly
import plotly.graph_objs as go
import plotly.express as px
import json
from sklearn.linear_model import LinearRegression
from scipy import stats

def generate_user_progress_data(user_profile, num_days=90):
    """
    Generate simulated progress data for a user over time
    
    Args:
        user_profile: Dict with keys: age, gender, weight, height, goal, activity, calories, protein, carbs, fat
        num_days: Number of days of historical data to generate
    
    Returns:
        DataFrame with daily progress records
    """
    np.random.seed(hash(str(user_profile.get('age', 0))) % 2**32)
    
    # Starting values
    start_weight = user_profile['weight']
    start_calories = user_profile['calories']
    goal = user_profile['goal']
    
    # Define realistic trends based on goal
    if 'Weight Loss' in goal or 'Loss' in goal:
        weight_trend = -0.02  # Lose ~0.5-1 kg per month
        calorie_variance = 100
    elif 'Muscle Gain' in goal or 'Gain' in goal:
        weight_trend = 0.015  # Gain ~0.3-0.5 kg per month
        calorie_variance = 150
    else:  # Maintenance
        weight_trend = 0.0
        calorie_variance = 80
    
    dates = []
    weights = []
    calories_consumed = []
    protein_intake = []
    carbs_intake = []
    fat_intake = []
    adherence_scores = []
    
    current_date = datetime.now() - timedelta(days=num_days)
    current_weight = start_weight
    
    for day in range(num_days + 1):
        # Add random fluctuations (water retention, etc.)
        daily_fluctuation = np.random.normal(0, 0.3)
        weight = current_weight + daily_fluctuation
        
        # Calories with adherence simulation
        adherence = np.random.beta(8, 2)  # Most days high adherence
        calorie = start_calories * adherence + np.random.normal(0, calorie_variance)
        
        # Macros with some correlation to calories
        protein = user_profile['protein'] * (calorie / start_calories) * np.random.uniform(0.9, 1.1)
        carbs = user_profile['carbs'] * (calorie / start_calories) * np.random.uniform(0.85, 1.15)
        fat = user_profile['fat'] * (calorie / start_calories) * np.random.uniform(0.9, 1.1)
        
        dates.append(current_date)
        weights.append(max(40, weight))  # Minimum realistic weight
        calories_consumed.append(max(800, calorie))  # Minimum safe calories
        protein_intake.append(max(30, protein))
        carbs_intake.append(max(50, carbs))
        fat_intake.append(max(20, fat))
        adherence_scores.append(adherence * 100)
        
        # Update for next day
        current_date += timedelta(days=1)
        current_weight += weight_trend + np.random.normal(0, 0.05)
    
    df = pd.DataFrame({
        'Date': dates,
        'Weight': weights,
        'Calories': calories_consumed,
        'Protein': protein_intake,
        'Carbs': carbs_intake,
        'Fat': fat_intake,
        'Adherence': adherence_scores
    })
    
    return df

def calculate_trends(df, metric='Weight'):
    """
    Calculate trend statistics for a given metric
    
    Returns dict with trend analysis
    """
    if len(df) < 7:
        return {'trend': 'insufficient_data', 'change': 0, 'avg': 0}
    
    # Linear regression for trend
    X = np.arange(len(df)).reshape(-1, 1)
    y = df[metric].values
    model = LinearRegression()
    model.fit(X, y)
    
    slope = model.coef_[0]
    start_value = df[metric].iloc[0]
    end_value = df[metric].iloc[-1]
    total_change = end_value - start_value
    percent_change = (total_change / start_value) * 100 if start_value != 0 else 0
    
    # Recent trend (last 2 weeks)
    recent_df = df.tail(14)
    recent_avg = recent_df[metric].mean()
    overall_avg = df[metric].mean()
    
    # Classify trend
    if abs(slope) < 0.01:
        trend_direction = 'stable'
    elif slope > 0:
        trend_direction = 'increasing'
    else:
        trend_direction = 'decreasing'
    
    return {
        'trend': trend_direction,
        'slope': round(slope, 4),
        'total_change': round(total_change, 2),
        'percent_change': round(percent_change, 2),
        'start_value': round(start_value, 2),
        'end_value': round(end_value, 2),
        'recent_avg': round(recent_avg, 2),
        'overall_avg': round(overall_avg, 2)
    }

def predict_future_values(df, metric='Weight', days_ahead=30):
    """
    Simple linear prediction for future values
    
    Returns array of predicted values
    """
    if len(df) < 7:
        return []
    
    X = np.arange(len(df)).reshape(-1, 1)
    y = df[metric].values
    
    model = LinearRegression()
    model.fit(X, y)
    
    # Predict future
    future_X = np.arange(len(df), len(df) + days_ahead).reshape(-1, 1)
    predictions = model.predict(future_X)
    
    return predictions.tolist()

def create_weight_progress_chart(df, user_goal=''):
    """
    Create line chart showing weight progress over time with trend line
    """
    fig = go.Figure()
    
    # Actual weight data
    fig.add_trace(go.Scatter(
        x=df['Date'],
        y=df['Weight'],
        mode='lines+markers',
        name='Actual Weight',
        line=dict(color='#667eea', width=2),
        marker=dict(size=6),
        hovertemplate='<b>%{x|%b %d, %Y}</b><br>Weight: %{y:.1f} kg<extra></extra>'
    ))
    
    # Trend line
    X = np.arange(len(df)).reshape(-1, 1)
    y = df['Weight'].values
    model = LinearRegression()
    model.fit(X, y)
    trend_line = model.predict(X)
    
    fig.add_trace(go.Scatter(
        x=df['Date'],
        y=trend_line,
        mode='lines',
        name='Trend',
        line=dict(color='#f093fb', width=2, dash='dash'),
        hovertemplate='<b>Trend</b><br>%{y:.1f} kg<extra></extra>'
    ))
    
    # Predictions (next 30 days)
    predictions = predict_future_values(df, 'Weight', 30)
    if predictions:
        future_dates = pd.date_range(df['Date'].iloc[-1] + timedelta(days=1), periods=30, freq='D')
        fig.add_trace(go.Scatter(
            x=future_dates,
            y=predictions,
            mode='lines',
            name='Prediction',
            line=dict(color='#4facfe', width=2, dash='dot'),
            hovertemplate='<b>Predicted</b><br>%{y:.1f} kg<extra></extra>'
        ))
    
    fig.update_layout(
        title={
            'text': f'⚖️ Weight Progress - {user_goal}',
            'x': 0.5,
            'xanchor': 'center',
            'font': {'size': 20}
        },
        xaxis_title='Date',
        yaxis_title='Weight (kg)',
        height=450,
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='white',
        hovermode='x unified',
        showlegend=True,
        legend=dict(orientation='h', yanchor='bottom', y=1.02, xanchor='right', x=1)
    )
    
    return json.dumps(fig, cls=plotly.utils.PlotlyJSONEncoder)

def create_calories_progress_chart(df, target_calories=2000):
    """
    Create chart showing calorie intake vs target with adherence zones
    """
    fig = go.Figure()
    
    # Target line
    fig.add_hline(
        y=target_calories,
        line_dash='dash',
        line_color='green',
        annotation_text=f'Target: {target_calories} cal',
        annotation_position='right'
    )
    
    # Acceptable range (±10%)
    fig.add_hrect(
        y0=target_calories * 0.9,
        y1=target_calories * 1.1,
        fillcolor='green',
        opacity=0.1,
        layer='below',
        line_width=0
    )
    
    # Actual calories
    fig.add_trace(go.Scatter(
        x=df['Date'],
        y=df['Calories'],
        mode='lines',
        name='Actual Calories',
        line=dict(color='#667eea', width=2),
        fill='tozeroy',
        fillcolor='rgba(102, 126, 234, 0.1)',
        hovertemplate='<b>%{x|%b %d}</b><br>Calories: %{y:.0f}<extra></extra>'
    ))
    
    # 7-day moving average
    df['Calories_MA7'] = df['Calories'].rolling(window=7, min_periods=1).mean()
    fig.add_trace(go.Scatter(
        x=df['Date'],
        y=df['Calories_MA7'],
        mode='lines',
        name='7-Day Average',
        line=dict(color='#f093fb', width=3),
        hovertemplate='<b>7-Day Avg</b><br>%{y:.0f} cal<extra></extra>'
    ))
    
    fig.update_layout(
        title={
            'text': '🔥 Calorie Intake Progress',
            'x': 0.5,
            'xanchor': 'center',
            'font': {'size': 20}
        },
        xaxis_title='Date',
        yaxis_title='Calories',
        height=450,
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='white',
        hovermode='x unified',
        showlegend=True
    )
    
    return json.dumps(fig, cls=plotly.utils.PlotlyJSONEncoder)

def create_macros_stacked_area_chart(df):
    """
    Create stacked area chart showing macro distribution over time
    """
    fig = go.Figure()
    
    # Convert grams to calories for visualization
    protein_cal = df['Protein'] * 4
    carbs_cal = df['Carbs'] * 4
    fat_cal = df['Fat'] * 9
    
    fig.add_trace(go.Scatter(
        x=df['Date'],
        y=protein_cal,
        mode='lines',
        name='Protein',
        stackgroup='one',
        fillcolor='#f093fb',
        line=dict(width=0.5, color='#f093fb'),
        hovertemplate='<b>Protein</b><br>%{y:.0f} cal<extra></extra>'
    ))
    
    fig.add_trace(go.Scatter(
        x=df['Date'],
        y=carbs_cal,
        mode='lines',
        name='Carbs',
        stackgroup='one',
        fillcolor='#4facfe',
        line=dict(width=0.5, color='#4facfe'),
        hovertemplate='<b>Carbs</b><br>%{y:.0f} cal<extra></extra>'
    ))
    
    fig.add_trace(go.Scatter(
        x=df['Date'],
        y=fat_cal,
        mode='lines',
        name='Fat',
        stackgroup='one',
        fillcolor='#43e97b',
        line=dict(width=0.5, color='#43e97b'),
        hovertemplate='<b>Fat</b><br>%{y:.0f} cal<extra></extra>'
    ))
    
    fig.update_layout(
        title={
            'text': '🥗 Macronutrient Distribution Over Time',
            'x': 0.5,
            'xanchor': 'center',
            'font': {'size': 20}
        },
        xaxis_title='Date',
        yaxis_title='Calories from Macros',
        height=450,
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='white',
        hovermode='x unified',
        showlegend=True
    )
    
    return json.dumps(fig, cls=plotly.utils.PlotlyJSONEncoder)

def create_adherence_heatmap(df):
    """
    Create calendar heatmap showing daily adherence scores
    """
    # Prepare data for heatmap
    df_copy = df.copy()
    df_copy['Week'] = df_copy['Date'].dt.isocalendar().week
    df_copy['DayOfWeek'] = df_copy['Date'].dt.dayofweek
    df_copy['WeekDate'] = df_copy['Date'] - pd.to_timedelta(df_copy['DayOfWeek'], unit='d')
    
    # Pivot for heatmap
    pivot = df_copy.pivot_table(
        values='Adherence',
        index='WeekDate',
        columns='DayOfWeek',
        aggfunc='mean'
    )
    
    # Day names
    day_names = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']
    
    fig = go.Figure(data=go.Heatmap(
        z=pivot.values,
        x=day_names,
        y=[d.strftime('%b %d') for d in pivot.index],
        colorscale=[
            [0, '#ff6b6b'],      # Red for low adherence
            [0.5, '#ffd93d'],    # Yellow for medium
            [1, '#6bcf7f']       # Green for high adherence
        ],
        text=pivot.values,
        texttemplate='%{z:.0f}%',
        textfont=dict(size=10),
        hovertemplate='<b>%{y} - %{x}</b><br>Adherence: %{z:.1f}%<extra></extra>',
        colorbar=dict(title='Adherence %')
    ))
    
    fig.update_layout(
        title={
            'text': '📅 Daily Adherence Calendar',
            'x': 0.5,
            'xanchor': 'center',
            'font': {'size': 20}
        },
        xaxis_title='Day of Week',
        yaxis_title='Week Starting',
        height=500,
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='white'
    )
    
    return json.dumps(fig, cls=plotly.utils.PlotlyJSONEncoder)

def get_progress_insights(df, user_goal=''):
    """
    Generate insights and recommendations based on progress data
    """
    insights = []
    
    # Weight trend analysis
    weight_trends = calculate_trends(df, 'Weight')
    if weight_trends['trend'] == 'decreasing' and 'Loss' in user_goal:
        insights.append({
            'type': 'positive',
            'icon': '🎯',
            'message': f"Great progress! You've lost {abs(weight_trends['total_change']):.1f} kg ({abs(weight_trends['percent_change']):.1f}%)"
        })
    elif weight_trends['trend'] == 'increasing' and 'Gain' in user_goal:
        insights.append({
            'type': 'positive',
            'icon': '💪',
            'message': f"Building well! You've gained {weight_trends['total_change']:.1f} kg ({weight_trends['percent_change']:.1f}%)"
        })
    elif weight_trends['trend'] == 'stable':
        insights.append({
            'type': 'neutral',
            'icon': '⚖️',
            'message': f"Weight stable at {weight_trends['recent_avg']:.1f} kg"
        })
    
    # Calorie adherence
    calorie_trends = calculate_trends(df, 'Calories')
    avg_adherence = df['Adherence'].mean()
    if avg_adherence >= 85:
        insights.append({
            'type': 'positive',
            'icon': '🌟',
            'message': f"Excellent adherence! Average: {avg_adherence:.0f}%"
        })
    elif avg_adherence >= 70:
        insights.append({
            'type': 'neutral',
            'icon': '👍',
            'message': f"Good adherence at {avg_adherence:.0f}%. Keep it up!"
        })
    else:
        insights.append({
            'type': 'warning',
            'icon': '⚠️',
            'message': f"Adherence at {avg_adherence:.0f}%. Consider meal planning."
        })
    
    # Consistency check (look at variance)
    weight_std = df['Weight'].std()
    if weight_std < 1.5:
        insights.append({
            'type': 'positive',
            'icon': '📊',
            'message': "Very consistent progress with minimal fluctuations"
        })
    
    # Protein intake
    protein_avg = df['Protein'].mean()
    if protein_avg >= 100:
        insights.append({
            'type': 'positive',
            'icon': '🥩',
            'message': f"Strong protein intake: {protein_avg:.0f}g/day average"
        })
    
    return insights
