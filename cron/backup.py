import os
import sys

# Add the parent directory of 'columns' to sys.path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../")))

import subprocess
import datetime
import time
import schedule
from pathlib import Path
from columns import DATABASE

# PostgreSQL connection parameters
PGHOST = DATABASE["host_name"]
PGUSER = DATABASE["user_name"]
PGPASSWORD = DATABASE["password"]
PGDATABASE = DATABASE["database_name"]


def export_patient_data():
    """
    Export all patient data to a timestamped CSV in cron/backups/.

    Runs a COPY TO STDOUT query that joins admin with all sub-tables (pastmedicalhistory,
    socialhistory, vitalstatistics, heightandweight, visualacuity, dental, fallrisk,
    physiotherapy, doctorsconsultation) and writes the result as a flat CSV with
    CSV-prefixed column names (e.g. vs_temperature, pmh_cough).

    Output file: cron/backups/YYYYMMDD_HHMMSS_patientdata.csv
    """
    # Get the script's directory and define the backups folder
    script_dir = Path(__file__).resolve().parent
    backups_dir = script_dir / "backups"
    backups_dir.mkdir(exist_ok=True)  # Create the backups folder if it doesn't exist

    # Generate a timestamped filename
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    output_path = backups_dir / f"{timestamp}_patientdata.csv"

    # PostgreSQL export query - Updated to match new backend schema
    query = f"""COPY (SELECT
    a.id,
    a.vid,
    a.family_group AS a_family_group,
    a.reg_date AS a_reg_date,
    a.queue_no AS a_queue_no,
	a.name AS a_name,
    a.khmer_name AS a_khmer_name,
    a.dob AS a_dob,
    a.age AS a_age,
    a.gender AS a_gender,
    a.village AS a_village,
    a.contact_no AS a_contact_no,
    a.pregnant AS a_pregnant,
    a.last_menstrual_period AS a_last_menstrual_period,
    a.drug_allergies AS a_drug_allergies,
    a.sent_to_id AS a_sent_to_id,
    pmh.cough AS pmh_cough,
    pmh.fever AS pmh_fever,
    pmh.blocked_nose AS pmh_blocked_nose,
    pmh.sore_throat AS pmh_sore_throat,
    pmh.night_sweats AS pmh_night_sweats,
    pmh.unintentional_weight_loss AS pmh_unintentional_weight_loss,
    pmh.tuberculosis AS pmh_tuberculosis,
    pmh.tuberculosis_has_been_treated AS pmh_tuberculosis_has_been_treated,
    pmh.diabetes AS pmh_diabetes,
    pmh.hypertension AS pmh_hypertension,
    pmh.hyperlipidemia AS pmh_hyperlipidemia,
    pmh.chronic_joint_pains AS pmh_chronic_joint_pains,
    pmh.chronic_muscle_aches AS pmh_chronic_muscle_aches,
    pmh.sexually_transmitted_disease AS pmh_sexually_transmitted_disease,
    pmh.specified_stds AS pmh_specified_stds,
    pmh.others AS pmh_others,
    sh.past_smoking_history AS sh_past_smoking_history,
    sh.no_of_years AS sh_no_of_years,
    sh.current_smoking_history AS sh_current_smoking_history,
    sh.cigarettes_per_day AS sh_cigarettes_per_day,
    sh.alcohol_history AS sh_alcohol_history,
    sh.how_regular AS sh_how_regular,
    vs.temperature AS vs_temperature,
    vs.spo2 AS vs_spo2,
    vs.systolic_bp1 AS vs_systolic_bp1,
    vs.diastolic_bp1 AS vs_diastolic_bp1,
    vs.systolic_bp2 AS vs_systolic_bp2,
    vs.diastolic_bp2 AS vs_diastolic_bp2,
    vs.avg_systolic_bp AS vs_avg_systolic_bp,
    vs.avg_diastolic_bp AS vs_avg_diastolic_bp,
    vs.hr1 AS vs_hr1,
    vs.hr2 AS vs_hr2,
    vs.avg_hr AS vs_avg_hr,
    vs.rand_blood_glucose_mmol_l AS vs_rand_blood_glucose_mmoll,
    vs.icope_high_bp AS vs_icope_high_bp,
    haw.height AS haw_height,
    haw.weight AS haw_weight,
    haw.bmi AS haw_bmi,
    haw.bmi_analysis AS haw_bmi_analysis,
    haw.paeds_height AS haw_paeds_height,
    haw.paeds_weight AS haw_paeds_weight,
    haw.icope_lost_weight_past_months AS haw_icope_lost_weight_past_months,
    haw.icope_no_desire_to_eat AS haw_icope_no_desire_to_eat,
    va.l_eye_vision AS va_l_eye_vision,
    va.r_eye_vision AS va_r_eye_vision,
    va.sent_to_opto AS va_sent_to_opto,
    va.referred_for_glasses AS va_referred_for_glasses,
    va.icope_eye_problem AS va_icope_eye_problem,
    va.icope_treated_for_diabetes_or_bp AS va_icope_treated_for_diabetes_or_bp,
    va.additional_intervention AS va_additional_intervention,
    d.fluoride_exposure AS d_fluoride_exposure,
    d.diet AS d_diet,
    d.bacterial_exposure AS d_bacterial_exposure,
    d.oral_symptoms AS d_oral_symptoms,
    d.drink_other_water AS d_drink_other_water,
    d.risk_for_dental_carries AS d_risk_for_dental_carries,
    d.icope_difficulty_chewing AS d_icope_difficulty_chewing,
    d.icope_pain_in_mouth AS d_icope_pain_in_mouth,
    d.dental_notes AS d_dental_notes,
    fr.side_to_side_balance AS fr_side_to_side_balance,
    fr.semi_tandem_balance AS fr_semi_tandem_balance,
    fr.tandem_balance AS fr_tandem_balance,
    fr.gait_speed_test AS fr_gait_speed_test,
    fr.chair_stand_test AS fr_chair_stand_test,
    fr.fall_risk_score AS fr_fall_risk_score,
    fr.icope_complete_chair_stands AS fr_icope_complete_chair_stands,
    fr.icope_chair_stands_time AS fr_icope_chair_stands_time,
    dc.well AS dc_well,
    dc.msk AS dc_msk,
    dc.cvs AS dc_cvs,
    dc.respi AS dc_respi,
    dc.gu AS dc_gu,
    dc.git AS dc_git,
    dc.eye AS dc_eye,
    dc.derm AS dc_derm,
    dc.others AS dc_others,
    dc.consultation_notes AS dc_consultation_notes,
    dc.diagnosis AS dc_diagnosis,
    dc.treatment AS dc_treatment,
    dc.referral_needed AS dc_referral_needed,
    dc.referral_loc AS dc_referral_loc,
    dc.remarks AS dc_remarks,
    p.subjective_assessment AS p_subjective_assessment,
    p.pain_scale AS p_pain_scale,
    p.objective_assessment AS p_objective_assessment,
    p.intervention AS p_intervention,
    p.evaluation AS p_evaluation
    FROM admin a
    LEFT JOIN pastmedicalhistory pmh ON a.id = pmh.id AND a.vid = pmh.vid
    LEFT JOIN socialhistory sh ON a.id = sh.id AND a.vid = sh.vid
    LEFT JOIN vitalstatistics vs ON a.id = vs.id AND a.vid = vs.vid
    LEFT JOIN heightandweight haw ON a.id = haw.id AND a.vid = haw.vid
    LEFT JOIN visualacuity va ON a.id = va.id AND a.vid = va.vid
    LEFT JOIN dental d ON a.id = d.id AND a.vid = d.vid
    LEFT JOIN fallrisk fr ON a.id = fr.id AND a.vid = fr.vid
    LEFT JOIN physiotherapy p ON a.id = p.id AND a.vid = p.vid
    LEFT JOIN doctorsconsultation dc ON a.id = dc.id AND a.vid = dc.vid
    ) TO STDOUT WITH CSV HEADER;
    """
    # Set environment variables for password authentication
    os.environ["PGPASSWORD"] = PGPASSWORD

    try:
        # Execute the psql command
        with open(output_path, "w") as output_file:
            subprocess.run(
                ["psql", "-h", PGHOST, "-U", PGUSER, "-d", PGDATABASE, "-c", query],
                stdout=output_file,
                check=True,
            )
        print(f"Data exported successfully to {output_path}")
    except subprocess.CalledProcessError as e:
        print(f"Error during export: {e}")
    finally:
        del os.environ["PGPASSWORD"]  # Remove sensitive data


# Function to export current drug stock inventory
def export_drug_stock():
    """
    Export current drug stock inventory.
    Format: One row per batch containing:
    - Drug fields (ATC code, generic name, brand name, etc.)
    - Batch fields (batch number, expiry date, supplier)
    - Location/quantity pairs (up to 10 pairs: location_1, quantity_1, location_2, quantity_2, ...)
    """
    # Get the script's directory and define the backups folder
    script_dir = Path(__file__).resolve().parent
    backups_dir = script_dir / "backups"
    backups_dir.mkdir(exist_ok=True)

    # Generate a timestamped filename
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    output_path = backups_dir / f"{timestamp}_drug_stock.csv"

    # PostgreSQL export query for drug stock inventory
    # Structure: One row per batch with drug fields + batch fields + location/quantity pairs
    query = f"""COPY (
    SELECT 
        -- Drug fields
        d.drug_code AS drug_code,
        d.generic_name AS generic_name,
        d.brand_name AS brand_name,
        d.dosage_form_code AS dosage_form_code,
        d.route_code AS route_code,
        d.strength_num AS strength_num,
        d.strength_unit_num AS strength_unit_num,
        d.strength_den AS strength_den,
        d.strength_unit_den AS strength_unit_den,
        d.dispense_unit AS dispense_unit,
        -- Batch fields
        db.batch_number AS batch_number,
        db.expiry_date AS expiry_date,
        db.supplier AS supplier,
        -- Location/quantity pairs (up to 10 pairs)
        MAX(CASE WHEN bl_rn = 1 THEN bl.location END) AS location_1,
        MAX(CASE WHEN bl_rn = 1 THEN bl.quantity END) AS quantity_1,
        MAX(CASE WHEN bl_rn = 2 THEN bl.location END) AS location_2,
        MAX(CASE WHEN bl_rn = 2 THEN bl.quantity END) AS quantity_2,
        MAX(CASE WHEN bl_rn = 3 THEN bl.location END) AS location_3,
        MAX(CASE WHEN bl_rn = 3 THEN bl.quantity END) AS quantity_3,
        MAX(CASE WHEN bl_rn = 4 THEN bl.location END) AS location_4,
        MAX(CASE WHEN bl_rn = 4 THEN bl.quantity END) AS quantity_4,
        MAX(CASE WHEN bl_rn = 5 THEN bl.location END) AS location_5,
        MAX(CASE WHEN bl_rn = 5 THEN bl.quantity END) AS quantity_5,
        MAX(CASE WHEN bl_rn = 6 THEN bl.location END) AS location_6,
        MAX(CASE WHEN bl_rn = 6 THEN bl.quantity END) AS quantity_6,
        MAX(CASE WHEN bl_rn = 7 THEN bl.location END) AS location_7,
        MAX(CASE WHEN bl_rn = 7 THEN bl.quantity END) AS quantity_7,
        MAX(CASE WHEN bl_rn = 8 THEN bl.location END) AS location_8,
        MAX(CASE WHEN bl_rn = 8 THEN bl.quantity END) AS quantity_8,
        MAX(CASE WHEN bl_rn = 9 THEN bl.location END) AS location_9,
        MAX(CASE WHEN bl_rn = 9 THEN bl.quantity END) AS quantity_9,
        MAX(CASE WHEN bl_rn = 10 THEN bl.location END) AS location_10,
        MAX(CASE WHEN bl_rn = 10 THEN bl.quantity END) AS quantity_10
    FROM drugs d
    JOIN drug_batches db ON d.id = db.drug_id
    JOIN (
        SELECT 
            bl.id,
            bl.batch_id,
            bl.location,
            bl.quantity,
            ROW_NUMBER() OVER (PARTITION BY bl.batch_id ORDER BY bl.id) AS bl_rn
        FROM batch_locations bl
        WHERE bl.quantity > 0
    ) bl ON db.id = bl.batch_id
    WHERE d.is_active = TRUE AND bl.quantity > 0
    GROUP BY d.id, d.drug_code, d.generic_name, d.brand_name, d.dosage_form_code, d.route_code,
             d.strength_num, d.strength_unit_num, d.strength_den, d.strength_unit_den, d.dispense_unit,
             db.id, db.batch_number, db.expiry_date, db.supplier
    ORDER BY d.id, db.batch_number
    ) TO STDOUT WITH CSV HEADER;
    """
    # Set environment variables for password authentication
    os.environ["PGPASSWORD"] = PGPASSWORD

    try:
        # Execute the psql command
        with open(output_path, "w") as output_file:
            subprocess.run(
                ["psql", "-h", PGHOST, "-U", PGUSER, "-d", PGDATABASE, "-c", query],
                stdout=output_file,
                check=True,
            )
        print(f"Drug stock inventory exported successfully to {output_path}")
    except subprocess.CalledProcessError as e:
        print(f"Error during drug stock export: {e}")
    finally:
        del os.environ["PGPASSWORD"]  # Remove sensitive data


# Schedule the task to run every minute
schedule.every(1).minutes.do(export_patient_data)
schedule.every(1).minutes.do(export_drug_stock)

print("Scheduled data export tasks. Running every minute...")
while True:
    schedule.run_pending()
    time.sleep(1)
