pipeline {
    agent any

    environment {
        DOCKER_IMAGE = 'shitty-user-api'
        DOCKER_TAG   = "${env.BUILD_ID}"
        APP_PORT     = '5050'
    }

    tools {
        python 'python3'
    }

    stages {
        stage('Checkout') {
            steps {
                checkout scm
            }
        }

        stage('Build') {
            steps {
                sh 'python3 -m venv venv'
                sh '. venv/bin/activate && pip install --quiet -r requirements.txt'
                sh 'docker build -t ${DOCKER_IMAGE}:${DOCKER_TAG} -t ${DOCKER_IMAGE}:latest .'
            }
        }

        stage('SAST - Static Analysis') {
            parallel {
                stage('Bandit (Python)') {
                    steps {
                        sh '''docker run --rm \\
                            -v ${PWD}:/app \\
                            pyca/bandit:latest \\
                            -r /app/main.py \\
                            -f json \\
                            -o /app/reports/bandit-report.json \\
                            --exit-zero 2>&1 || true'''
                    }
                }
                stage('Trivy FS Scan') {
                    steps {
                        sh '''mkdir -p reports && docker run --rm \\
                            -v ${PWD}:/app \\
                            -v /Users/itsmedigio/.colima/default/docker.sock:/var/run/docker.sock \\
                            aquasec/trivy:latest \\
                            fs --format sarif \\
                            -o /app/reports/trivy-sast.sarif \\
                            --exit-code 0 \\
                            /app'''
                    }
                }
            }
        }

        stage('SCA - Composition Analysis') {
            steps {
                sh '''mkdir -p reports && docker run --rm \\
                    -v ${PWD}:/app \\
                    aquasec/trivy:latest \\
                    fs --scanners vuln \\
                    --format sarif \\
                    -o /app/reports/trivy-sca.sarif \\
                    --exit-code 0 \\
                    /app/requirements.txt'''
            }
        }

        stage('SBOM Generation') {
            steps {
                sh '''mkdir -p reports && docker run --rm \\
                    -v ${PWD}:/app \\
                    -v /Users/itsmedigio/.colima/default/docker.sock:/var/run/docker.sock \\
                    anchore/syft:latest \\
                    dir:/app \\
                    -o cyclonedx-json=/app/reports/sbom.cdx.json'''
            }
        }

        stage('DAST - Dynamic Analysis') {
            steps {
                script {
                    sh 'docker rm -f shitty-api-dast 2>/dev/null || true'
                    sh '''docker run -d \\
                        --name shitty-api-dast \\
                        -p ${APP_PORT}:${APP_PORT} \\
                        ${DOCKER_IMAGE}:${DOCKER_TAG}'''
                    sh '''for i in $(seq 1 12); do
                        curl -s http://host.docker.internal:${APP_PORT}/ > /dev/null 2>&1 && break
                        echo "Waiting for app... attempt \$i"
                        sleep 5
                    done'''
                    sh '''mkdir -p reports && docker run --rm \\
                        --network host \\
                        -v ${PWD}/reports:/zap/wrk \\
                        ghcr.io/zaproxy/zaproxy:stable \\
                        zap-full-scan.py \\
                        -t http://host.docker.internal:${APP_PORT} \\
                        -r zap-report.html \\
                        -w zap-report.md \\
                        -x zap-report.xml \\
                        -J zap-report.json \\
                        -I \\
                        -z "config api.key=changeme" 2>&1 || true'''
                    sh 'docker rm -f shitty-api-dast 2>/dev/null || true'
                }
            }
        }
    }

    post {
        always {
            archiveArtifacts artifacts: 'reports/**/*', fingerprint: true
            junit allowEmptyResults: true, testResults: 'reports/zap-report.xml'
            publishHTML([
                allowMissing         : true,
                alwaysLinkToLastBuild: true,
                keepAll              : true,
                reportDir            : 'reports',
                reportFiles          : 'zap-report.html',
                reportName           : 'ZAP DAST Report'
            ])
            sh 'docker rm -f shitty-api-dast 2>/dev/null || true'
            sh 'docker image prune -f 2>/dev/null || true'
        }
    }
}
