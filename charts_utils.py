# import streamlit as st
# import pandas as pd

# def display_visual_analysis(df):
#     """מציג ניתוח ויזואלי של נתוני הפניות והמשובים הארגוניים"""
#     st.header("📈 ניתוח נתונים ויזואלי")
    
#     if df.empty:
#         st.info("אין מספיק נתונים במערכת להצגת גרפים.")
#         return

#     # שורת מדדים עליונה לסיכום מהיר
#     col_m1, col_m2, col_m3 = st.columns(3)
#     with col_m1:
#         st.metric("סה-כ פניות / משובים", len(df))
#     with col_m2:
#         urgent_count = len(df[df['urgency'] >= 8])
#         st.metric("פניות דחופות (8+)", urgent_count, delta=urgent_count, delta_color="inverse")
#     with col_m3:
#         avg_sent = round(df['sentiment'].mean(), 1)
#         st.metric("מדד סנטימנט ממוצע", f"{avg_sent}/5")

#     st.divider()

#     # גרפים בשתי עמודות
#     col1, col2 = st.columns(2)

#     with col1:
#         st.subheader("התפלגות לפי קטגוריות")
#         cat_data = df['category'].value_counts()
#         st.bar_chart(cat_data, color="#3b82f6")
#         st.caption("כמות פניות לכל תחום (פיננסי, קריירה, משפחתי וכו')")

#     with col2:
#         st.subheader("סטטוס טיפול בפניות")
#         status_data = df['status'].value_counts()
#         st.area_chart(status_data, color="#10b981")
#         st.caption("תמונת מצב של התקדמות הטיפול בצוותים בארגון")

#     st.divider()

#     # גרף דחיפות לאורך זמן (לפי מזהה פנייה)
#     st.subheader("מגמת דחיפות הפניות לאורך זמן")
#     df_sorted = df.sort_values('id')
#     st.line_chart(df_sorted.set_index('id')['urgency'], color="#ef4444")
#     st.caption("גרף המציג את רמת הדחיפות של הפניות האחרונות שהתקבלו במערכת")



import streamlit as st
import pandas as pd
import plotly.express as px

def display_visual_analysis(df):
    """מציג ניתוח ויזואלי אינטראקטיבי מתקדם באמצעות Plotly של נתוני הפניות והמשובים הארגוניים"""
    st.header("📈 ניתוח נתונים ויזואלי מתקדם (Plotly)")
    
    if df.empty:
        st.info("אין מספיק נתונים במערכת להצגת גרפים.")
        return

    # שורת מדדים עליונה לסיכום מהיר
    col_m1, col_m2, col_m3 = st.columns(3)
    with col_m1:
        st.metric("סה-כ פניות / משובים", len(df))
    with col_m2:
        urgent_count = len(df[df['urgency'] >= 8])
        st.metric("פניות דחופות (8+)", urgent_count, delta=urgent_count, delta_color="inverse")
    with col_m3:
        avg_sent = round(df['sentiment'].mean(), 1)
        st.metric("מדד סנטימנט ממוצע", f"{avg_sent}/5")

    st.divider()

    # גרפים בשתי עמודות
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("התפלגות לפי קטגוריות")
        if 'category' in df.columns:
            cat_counts = df['category'].value_counts().reset_index()
            cat_counts.columns = ['קטגוריה', 'כמות']
            
            # יצירת גרף עוגה/דונאט אינטראקטיבי עם Plotly
            fig_cat = px.pie(
                cat_counts, 
                names='קטגוריה', 
                values='כמות', 
                hole=0.4,
                color_discrete_sequence=px.colors.qualitative.Bold
            )
            fig_cat.update_layout(margin=dict(t=20, b=20, l=20, r=20), height=350)
            st.plotly_chart(fig_cat, use_container_width=True)
            st.caption("פילוח הפניות לפי תחומי תוכן בארגון (עם מעבר עכבר אינטראקטיבי)")

    with col2:
        st.subheader("סטטוס טיפול בפניות")
        if 'status' in df.columns:
            status_counts = df['status'].value_counts().reset_index()
            status_counts.columns = ['סטטוס', 'כמות']
            
            # יצירת גרף עמודות אינטראקטיבי לסטטוסים
            fig_status = px.bar(
                status_counts, 
                x='סטטוס', 
                y='כמות', 
                text='כמות',
                color='סטטוס',
                color_discrete_sequence=px.colors.qualitative.Prism
            )
            fig_status.update_layout(margin=dict(t=20, b=20, l=20, r=20), height=350, showlegend=False)
            st.plotly_chart(fig_status, use_container_width=True)
            st.caption("תמונת מצב עדכנית של התקדמות הטיפול בפניות הצוותים")

    st.divider()

    # גרף דחיפות לאורך זמן (לפי מזהה פנייה) עם קווים ונקודות מרחפות
    st.subheader("מגמת דחיפות הפניות לאורך זמן")
    if 'id' in df.columns and 'urgency' in df.columns:
        df_sorted = df.sort_values('id')
        
        fig_trend = px.line(
            df_sorted, 
            x='id', 
            y='urgency', 
            markers=True,
            hover_data=['name', 'category', 'status'] if 'name' in df.columns else None,
            labels={'id': 'מזהה פנייה (ID)', 'urgency': 'רמת דחיפות (1-10)'}
        )
        fig_trend.update_traces(line_color='#ef4444', marker_size=8)
        fig_trend.update_layout(margin=dict(t=20, b=20, l=20, r=20), height=400)
        
        st.plotly_chart(fig_trend, use_container_width=True)
        st.caption("מעבר עם העכבר על הנקודות יציג פרטים נוספים על כל פנייה (שם, קטגוריה וסטטוס)")