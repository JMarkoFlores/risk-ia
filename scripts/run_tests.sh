#!/bin/bash
set -e

echo "=== Ejecutando Suite de Pruebas Automatizadas de RiskIA ==="
export TESTING=true
pytest tests/ -v --disable-warnings

echo "=== Todas las pruebas críticas se ejecutaron exitosamente ==="
