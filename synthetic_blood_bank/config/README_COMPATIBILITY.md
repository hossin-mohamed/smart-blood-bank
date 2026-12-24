# Blood Group Compatibility Matrix and Reference Rules

## Overview
This document outlines the medical reference rules for blood group compatibility across different blood products.

## Compatibility Rules by Product Type

### 1. Red Blood Cells (packed_RBC) & Whole Blood
- **Universal Donor:** O- (can be given to all ABO/Rh types in emergencies)
- **Universal Recipient:** AB+ (can receive red cells from all blood types)
- **Rules:**
  - Recipients with Rh-negative blood should only receive Rh-negative RBCs.
  - Recipients with Rh-positive blood can receive Rh-positive or Rh-negative RBCs.

| Recipient Blood Group | Compatible Donor RBC Groups |
|-----------------------|-----------------------------|
| O-                    | O-                          |
| O+                    | O+, O-                      |
| A-                    | A-, O-                      |
| A+                    | A+, A-, O+, O-              |
| B-                    | B-, O-                      |
| B+                    | B+, B-, O+, O-              |
| AB-                   | AB-, A-, B-, O-             |
| AB+                   | All groups                  |

### 2. Plasma (Fresh Frozen Plasma - FFP) & Cryoprecipitate
- **Universal Donor:** AB+ / AB- (AB plasma contains no anti-A or anti-B antibodies)
- **Universal Recipient:** O- / O+
- **Note:** Plasma compatibility is the reverse of RBC compatibility.

| Recipient Blood Group | Compatible Donor Plasma Groups |
|-----------------------|--------------------------------|
| O                     | O, A, B, AB (AB preferred)     |
| A                     | A, AB                          |
| B                     | B, AB                          |
| AB                    | AB only                        |

### 3. Platelets (Platelet Concentrate)
- ABO-identical platelets are preferred to ensure optimal post-transfusion increment.
- Rh-negative recipients should ideally receive Rh-negative platelets to avoid Rh-sensitization.

## Model Limitation Notice (v1 Dataset)
In this synthetic dataset version (v1):
- Blood group compatibility cross-matching is **NOT** simulated during inventory allocation.
- Demand for a specific blood group is fulfilled strictly using stock of that identical blood group.
- Donor blood groups represent actual collected donor types, and patient demand represents actual recipient types.
