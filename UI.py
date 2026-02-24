import gradio as gr

from case_definition_screening_ui import build_case_definition_screening_tab
from data_ui import build_data_tab
from alert_outbreak_ui import build_alert_outbreak_tab
from confirm_diagnosis_ui import build_confirm_diagnosis_tab
from control_prevention_ui import build_control_prevention_tab
from investigation_support_ui import build_investigation_support_tab
from develop_hypotheses_ui import build_develop_hypotheses_tab
from descriptive_epidemiology_ui import build_descriptive_epidemiology_tab
from data_dashboard_ui import build_data_tab
from history_ui import build_history_tab
from response_readiness_ui import build_response_readiness_tab
from settings_tab import build_settings_tab
from google_trends_ui import build_google_trends_tab








def build_app():
    with gr.Blocks(title="Epidemiological Surveillance Assistant") as app:

        gr.Markdown("# Epidemiological Surveillance Assistant")
        gr.Markdown(
            "Decision support platform for disease surveillance. "
            "All outputs must be reviewed by the surveillance focal point."
        )

        with gr.Tabs():

            # ------------------------------------------------
            # Case Definition Screening
            # ------------------------------------------------
            with gr.Tab("Case Definition Screening"):
                build_case_definition_screening_tab()

            # ------------------------------------------------
            # Alert & Outbreak Checker (NEW)
            # ------------------------------------------------
            with gr.Tab("Alert & Outbreak Checker"):
                build_alert_outbreak_tab()
            with gr.Tab("Confirm Diagnosis"):
                build_confirm_diagnosis_tab()

            with gr.Tab("Investigation Support"):
                 build_investigation_support_tab()

            # ------------------------------------------------
            # Data
            # ------------------------------------------------
           
            with gr.Tab("Data Dashboard"):
                build_data_tab()
            with gr.Tab("Google Trends"):
                build_google_trends_tab()


            # ------------------------------------------------
            # Placeholders for future tabs
            # ------------------------------------------------
            

            with gr.Tab("Control & Prevention Measures"):
                build_control_prevention_tab()


            with gr.Tab("Develop Hypotheses"):
                  build_develop_hypotheses_tab()


            with gr.Tab("Descriptive Epidemiology"):
                build_descriptive_epidemiology_tab()
            with gr.Tab("History"):
                build_history_tab()
            with gr.Tab("Response Readiness"):
                 build_response_readiness_tab()  # pass model later if needed
            

            with gr.Tab("Settings"):
                 build_settings_tab()



    return app


if __name__ == "__main__":
    app = build_app()
    app.launch()
