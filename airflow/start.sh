#!/bin/zsh
# Airflow 실행: 웹 UI http://localhost:8080 (로그인 정보는 airflow/simple_auth_manager_passwords.json.generated)
cd "${0:A:h}/.."
export AIRFLOW_HOME="$PWD/airflow"
export PATH="$PWD/.venv-airflow/bin:$PATH"   # standalone 이 하위 프로세스로 airflow 를 실행함
export AIRFLOW__CORE__DAGS_FOLDER="$AIRFLOW_HOME/dags"
export AIRFLOW__CORE__LOAD_EXAMPLES=False
export AIRFLOW__CORE__DEFAULT_TIMEZONE=Asia/Seoul
exec airflow "${@:-standalone}"
