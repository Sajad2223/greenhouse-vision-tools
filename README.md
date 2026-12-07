# Greenhouse Vision Tools

A collection of camera-acquisition and sensor utilities for greenhouse deployments on small Linux computers. It includes camera discovery, capture helpers and small/nano installation variants.

## Getting started

Python with NumPy and OpenCV. Depending on the hardware, scripts also use Picamera2, RealSense, serial, MQTT and sensor libraries. Inspect the chosen deployment script before installing board-specific packages.

## Project structure

`yorocamv1_2_3_20260703.py` contains camera acquisition. `public_v1_0_12_20260131.py` contains shared helpers. `small/` and `nano/` contain deployment variants.

## Configuration

Choose the root, `small/` or `nano/` deployment for the target board. Configure device addresses, camera options and capture paths in that deployment before starting acquisition.
