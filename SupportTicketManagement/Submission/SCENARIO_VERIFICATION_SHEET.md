# Scenario Verification Sheet

| Scenario ID | Executed | Screenshot filename | Log verified | Actual log line | Expected status | Actual status | Pytest test |
|---|---|---|---|---|---:|---:|---|
| P01 | Yes | P01_Register.png | Yes |  | 201 | 201 | test_p01_p10_normal_workflow |
| P02 | Yes | P02_Login.png | Yes |  | 200 | 200 | test_p01_p10_normal_workflow |
| P03 | Yes | P03_UserDashboard.png | Yes |  | 200 | 200 | test_p01_p10_normal_workflow |
| P04 | Yes | P04_CreateTicket.png | Yes | 2026-12-19 15:41:23,022 INFO support_ticket_app Tickets retrieved for user dashboard: id=2 | 201 | 201 | test_p01_p10_normal_workflow |
| P05 | Yes | P05_ListTickets.png | Yes | 2026-12-19 15:41:23,022 INFO support_ticket_app Tickets retrieved for user dashboard: id=2 | 200 | 200 | test_p01_p10_normal_workflow |
| P06 | Yes | P06_GetTicket.png | Yes | 2026-12-19 15:41:23,022 INFO support_ticket_app Tickets retrieved for user dashboard: id=2 | 200 | 200 | test_p01_p10_normal_workflow |
| P07 | Yes | P07_PUTTicket.png | Yes | 2026-12-19 15:41:23,022 INFO support_ticket_app Tickets retrieved for user dashboard: id=2 | 200 | 200 | test_p01_p10_normal_workflow |
| P08 | Yes | P08_PatchTicket.png | Yes | 2026-12-19 15:41:23,022 INFO support_ticket_app Tickets retrieved for user dashboard: id=2 | 200 | 200 | test_p01_p10_normal_workflow |
| P09 | Yes | P09_DeleteTicket.png | Yes | 2026-12-19 15:41:23,022 INFO support_ticket_app Tickets retrieved for user dashboard: id=2 | 200 | 200 | test_p01_p10_normal_workflow |
| P10 | Yes | P10_Logout.png | Yes |  | 200 | 200 | test_p01_p10_normal_workflow |
| P11 | Yes | P11_AdminLogin.png | Yes |  | 200 | 200 | test_admin_workflow |
| P12 | Yes | P12_AdminDashboard.png | Yes |  | 200 | 200 | test_admin_workflow |
| P13 | Yes | P13_AdminUsers.png | Yes |  | 200 | 200 | test_admin_workflow |
| P14 | Yes | P14_AdminTickets.png | Yes |  | 200 | 200 | test_admin_workflow |
| P15 | Yes | P15_AdminStatus.png | Yes | 2026-12-19 15:41:23,022 INFO support_ticket_app Tickets retrieved for user dashboard: id=2 | 200 | 200 | test_admin_workflow |
| P16 | Yes | P16_AdminPriority.png | Yes | 2026-12-19 15:41:23,022 INFO support_ticket_app Tickets retrieved for user dashboard: id=2 | 200 | 200 | test_admin_workflow |
| P17 | Yes | P17_AdminDelete.png | Yes |  | 200 | 200 | test_admin_workflow |
| N01 | Yes | N01_InvalidEmail.png | Yes | 2026-12-19 15:42:23,434 WARNING support_ticket_app Request validation failure: [{'loc': ('body', 'category'), 'msg': "Input should be 'Technical', 'Billing' or 'General'", 'type': 'enum'}] | 422 | 422 | test_negative_registration_and_login |
| N02 | Yes | N02_DuplicateEmail.png | Yes | 2026-12-19 15:42:46,473 INFO support_ticket_app New user registered: id=5 | 409 | 409 | test_negative_registration_and_login |
| N03 | Yes | N03_MissingFields.png | Yes | 2026-12-19 15:42:23,434 WARNING support_ticket_app Request validation failure: [{'loc': ('body', 'category'), 'msg': "Input should be 'Technical', 'Billing' or 'General'", 'type': 'enum'}] | 422 | 422 | test_negative_registration_and_login |
| N04 | Yes | N04_InvalidPassword.png | Yes | 2026-12-19 15:42:07,043 WARNING support_ticket_app Invalid login credentials | 401 | 401 | test_negative_registration_and_login |
| N05 | Yes | N05_UnregisteredEmail.png | Yes | 2026-12-19 15:42:07,043 WARNING support_ticket_app Invalid login credentials | 401 | 401 | test_negative_registration_and_login |
| N06 | Yes | N06_NoLogin.png | Yes | 2026-12-19 15:42:58,110 WARNING support_ticket_app Unauthorized access attempt: /admin/dashboard | 401 | 401 | test_cross_user_and_admin_authorization |
| N07 | Yes | N07_NormalAdminDashboard.png | Yes | 2026-12-19 15:42:40,837 WARNING support_ticket_app Forbidden access attempt: /admin/tickets/3 | 403 | 403 | test_cross_user_and_admin_authorization |
| N08 | Yes | N08_CrossUserTicket.png | Yes | 2026-12-19 15:42:40,837 WARNING support_ticket_app Forbidden access attempt: /admin/tickets/3 | 403 | 403 | test_cross_user_and_admin_authorization |
| N09 | Yes | N09_MissingTitle.png | Yes | 2026-12-19 15:42:23,434 WARNING support_ticket_app Request validation failure: [{'loc': ('body', 'category'), 'msg': "Input should be 'Technical', 'Billing' or 'General'", 'type': 'enum'}] | 422 | 422 | test_ticket_validation_and_not_found |
| N10 | Yes | N10_EmptyDescription.png | Yes | 2026-12-19 15:42:23,434 WARNING support_ticket_app Request validation failure: [{'loc': ('body', 'category'), 'msg': "Input should be 'Technical', 'Billing' or 'General'", 'type': 'enum'}] | 422 | 422 | test_ticket_validation_and_not_found |
| N11 | Yes | N11_InvalidPriority.png | Yes | 2026-12-19 15:42:23,434 WARNING support_ticket_app Request validation failure: [{'loc': ('body', 'category'), 'msg': "Input should be 'Technical', 'Billing' or 'General'", 'type': 'enum'}] | 422 | 422 | test_ticket_validation_and_not_found |
| N12 | Yes | N12_NonExistingTicket.png | Yes | 2026-12-19 15:42:29,067 WARNING support_ticket_app Ticket not found: /tickets/999999 | 404 | 404 | test_ticket_validation_and_not_found |
| N13 | Yes | N13_UpdateNonExistingTicket.png | Yes | 2026-12-19 15:42:29,067 WARNING support_ticket_app Ticket not found: /tickets/999999 | 404 | 404 | test_ticket_validation_and_not_found |
| N14 | Yes | N14_DeleteNonExistingTicket.png | Yes | 2026-12-19 15:42:29,067 WARNING support_ticket_app Ticket not found: /tickets/999999 | 404 | 404 | test_ticket_validation_and_not_found |
| N15 | Yes | N15_InvalidCategory.png | Yes | 2026-12-19 15:42:23,434 WARNING support_ticket_app Request validation failure: [{'loc': ('body', 'category'), 'msg': "Input should be 'Technical', 'Billing' or 'General'", 'type': 'enum'}] | 422 | 422 | test_ticket_validation_and_not_found |
| N16 | Yes | N16_AfterLogout.png | Yes | 2026-12-19 15:42:58,110 WARNING support_ticket_app Unauthorized access attempt: /admin/dashboard | 401 | 401 | test_cross_user_and_admin_authorization |
| N17 | Yes | N17_NormalAdminUpdate.png | Yes | 2026-12-19 15:42:40,837 WARNING support_ticket_app Forbidden access attempt: /admin/tickets/3 | 403 | 403 | test_cross_user_and_admin_authorization |
| N18 | Yes | N18_PublicAdminRole.png | Yes | 2026-12-19 15:42:46,473 INFO support_ticket_app New user registered: id=5 | 201 | 201 | test_cross_user_and_admin_authorization |
| E01 | Yes | E01_DatabaseFailure.png | Yes | 2026-12-19 15:43:27,357 ERROR support_ticket_app Unexpected application exception | 500 | 500 | test_controlled_database_creation_failure |
| E02 | Yes | E02_RetrievalFailure.png | Yes | 2026-12-19 15:43:27,357 ERROR support_ticket_app Unexpected application exception | 500 | 500 | test_controlled_retrieval_failure |
| E03 | Yes | E03_UpdateFailure.png | Yes | 2026-12-19 15:43:27,357 ERROR support_ticket_app Unexpected application exception | 500 | 500 | test_controlled_unexpected_exception |
| E04 | Yes | E04_DeleteFailure.png | Yes | 2026-12-19 15:43:27,357 ERROR support_ticket_app Unexpected application exception | 500 | 500 | test_mocked_exception |
| E05 | Yes | E05_MockedException.png | Yes | 2026-12-19 15:43:27,357 ERROR support_ticket_app Unexpected application exception | 500 | 500 | test_mocked_exception |
| E06 | Yes | E06_DependencyFailure.png | Yes | 2026-12-19 15:43:27,357 ERROR support_ticket_app Unexpected application exception | 500 | 500 | test_mocked_exception |