export interface paths {
    "/api/entity/{entity}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Create Entity
         * @description Create a new entity record.
         *
         *     Returns 201 Created on success. Errors use proper HTTP status codes:
         *     404 (entity not found), 403 (forbidden), 422 (validation), 409 (integrity).
         */
        post: operations["create_entity_api_entity__entity__post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/entity/{entity}/{id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        /**
         * Update Entity
         * @description Update an existing entity record by ID.
         *
         *     Returns 200 OK on success. Errors use proper HTTP status codes:
         *     404 (entity/record not found), 403 (forbidden/immutable), 422 (validation),
         *     409 (integrity).
         */
        put: operations["update_entity_api_entity__entity___id__put"];
        post?: never;
        /**
         * Delete Entity
         * @description Delete a single record by ID using REST DELETE method.
         *
         *     Returns 200 OK on success. Errors use proper HTTP status codes:
         *     404 (entity/record not found), 403 (forbidden), 422 (validation),
         *     409 (foreign key violation).
         */
        delete: operations["delete_entity_api_entity__entity___id__delete"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/entity/{entity}/actions/{action_name}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Collection Action
         * @description Execute a collection-level (id-less) server action on an entity.
         *
         *     Document-level actions (which require a record id) live at
         *     POST /{entity}/{id}/action/{action_name} (see entity_actions.py).
         */
        post: operations["collection_action_api_entity__entity__actions__action_name__post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/entity/{entity}/bulk-delete": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Bulk Delete Entity
         * @description Delete multiple records by IDs in a single transaction.
         *
         *     Returns 200 OK on full success, 207 Multi-Status on partial failure
         *     (body carries per-record details), and proper 4xx for permission/not-found.
         */
        post: operations["bulk_delete_entity_api_entity__entity__bulk_delete_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/entity/{entity}/list": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Get Entity List
         * @description List records for an entity with optional link enrichment and field filtering.
         *
         *     Args:
         *         entity: Entity name
         *         page: Page number (1-indexed)
         *         page_size: Number of records per page
         *         sort_field: Field to sort by
         *         sort_order: Sort direction (asc or desc)
         *         filter_field: Field to filter on
         *         filter_value: Filter value
         *         enrich_links: Whether to fetch and inject link field display names
         *         fields: Field mode - "smart" (in_list_view + condition refs) or "all"
         */
        get: operations["get_entity_list_api_entity__entity__list_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/entity/{entity}/detail/{id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Get Entity Detail
         * @description Get a single record by ID.
         */
        get: operations["get_entity_detail_api_entity__entity__detail__id__get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/entity/{entity}/schema": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Get Entity Schema
         * @description Return the JSON Schema for the entity's write and read Pydantic models.
         *
         *     Clients (frontend, integrations) can use this to:
         *     - Understand required vs optional fields
         *     - Determine field types for dynamic form rendering
         *     - Validate payloads client-side before submitting
         *
         *     Requires ``read`` permission on the entity.
         */
        get: operations["get_entity_schema_api_entity__entity__schema_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/entity/{entity}/{record_id}/workflow-progress": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Get Workflow Progress */
        get: operations["get_workflow_progress_api_entity__entity___record_id__workflow_progress_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/entity/{entity}/workflow": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Workflow Action
         * @description Execute a workflow transition.
         */
        post: operations["workflow_action_api_entity__entity__workflow_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/entity/{entity}/{id}/action/{action_name}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Document Action
         * @description Execute a server action on a document (Frappe-style).
         *
         *     Accepts an optional JSON body with a `payload` dict that will be passed
         *     to the handler (e.g. serial numbers collected from a frontend modal).
         *
         *     The handler method is responsible for all validation (including
         *     workflow state checks). The framework only checks entity existence,
         *     permissions, and record existence.
         */
        post: operations["document_action_api_entity__entity___id__action__action_name__post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/entity/{entity}/{record_id}/audit": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Get Audit Trail
         * @description Get audit trail for a specific entity record.
         */
        get: operations["get_audit_trail_api_entity__entity___record_id__audit_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/entity/{entity}/{record_id}/print": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Print Preview
         * @description Return printable HTML for an entity record.
         */
        get: operations["print_preview_api_entity__entity___record_id__print_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/entity/{entity}/{record_id}/print/pdf": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Print Pdf
         * @description Generate and return a PDF for an entity record.
         */
        get: operations["print_pdf_api_entity__entity___record_id__print_pdf_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/entity/{child_entity}/grouped-options": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Get Grouped Options
         * @description Get options grouped by parent for parent_child_link field type.
         */
        get: operations["get_grouped_options_api_entity__child_entity__grouped_options_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/entity/{entity}/options": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Get Entity Options
         * @description Get options for link field (combo box/select).
         */
        get: operations["get_entity_options_api_entity__entity__options_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/entity/query-options": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Post Query Options
         * @description Execute a whitelisted query for query_link field type.
         */
        post: operations["post_query_options_api_entity_query_options_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/entity/{entity}/prefill": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Get Entity Prefill
         * @description Return pre-fill values for a new record of the given entity.
         *
         *     Reads the "prefill" key from the entity JSON metadata and resolves
         *     dynamic tokens like "today" and "now" to actual values.
         *
         *     Foreign-key prefills from query params are handled separately by the
         *     frontend and are NOT changed here.
         */
        get: operations["get_entity_prefill_api_entity__entity__prefill_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/entity/{entity}/{record_id}/children/{child_entity}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Get Child Records
         * @description Get all child records for a parent entity record.
         */
        get: operations["get_child_records_api_entity__entity___record_id__children__child_entity__get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/entity/{entity}/{record_id}/children/{child_entity}/bulk-save": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Bulk Save Child Records
         * @description Bulk save child records for a parent entity in a single atomic transaction.
         *
         *     For each row in request.rows:
         *     - If row has an 'id' that exists in DB → update
         *     - If row has no 'id' or id is empty → create new
         *     For each id in request.deleted_ids:
         *     - Delete the record
         *
         *     All operations happen in one transaction (atomic).
         */
        post: operations["bulk_save_child_records_api_entity__entity___record_id__children__child_entity__bulk_save_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/entity/{entity}/{record_id}/attachments": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * List Attachments
         * @description List attachments for a record.  Delegates to system/attachments.
         */
        get: operations["list_attachments_api_entity__entity___record_id__attachments_get"];
        put?: never;
        /**
         * Upload Attachment
         * @description Upload a file attachment.  Delegates to system/attachments.
         */
        post: operations["upload_attachment_api_entity__entity___record_id__attachments_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/entity/{entity}/{record_id}/attachments/{attachment_id}/download": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Download Attachment
         * @description Download a file.  Delegates to system/attachments.
         */
        get: operations["download_attachment_api_entity__entity___record_id__attachments__attachment_id__download_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/entity/{entity}/{record_id}/attachments/{attachment_id}/view": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * View Attachment
         * @description View a file inline.  Delegates to system/attachments.
         */
        get: operations["view_attachment_api_entity__entity___record_id__attachments__attachment_id__view_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/entity/{entity}/{record_id}/attachments/{attachment_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        post?: never;
        /**
         * Delete Attachment
         * @description Delete an attachment.  Delegates to system/attachments.
         */
        delete: operations["delete_attachment_api_entity__entity___record_id__attachments__attachment_id__delete"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/entity/{entity}/tree": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Get Entity Tree
         * @description Get tree data for an entity.
         */
        get: operations["get_entity_tree_api_entity__entity__tree_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/entity/{entity}/fetch_from/{record_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Get Fetch From Fields
         * @description Return only the requested fields from a linked record plus display
         *     titles for any link fields among them.
         *
         *     Called by the frontend useFetchFrom composable when a source link
         *     field changes. Much lighter than GET /entity/detail/{id} because it:
         *       1. Selects only the requested columns from the DB.
         *       2. Resolves display titles only for those link fields.
         */
        get: operations["get_fetch_from_fields_api_entity__entity__fetch_from__record_id__get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/meta/modules": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Get Modules
         * @description Get all module metadata with labels and icons.
         */
        get: operations["get_modules_api_meta_modules_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/meta": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Get Meta List
         * @description List all entities the user has access to.
         */
        get: operations["get_meta_list_api_meta_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/meta/reload": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Reload Meta
         * @description Reload all entity metadata into the registry.
         *
         *     Superuser-only helper for development: uvicorn does not watch entity
         *     JSON files, so hand-edited UI config needs an explicit reload (model
         *     changes still require a process restart, same as before).
         */
        post: operations["reload_meta_api_meta_reload_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/auth/login": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Login
         * @description Authenticate, open a server-side session, and return the access token and boot payload.
         */
        post: operations["login_api_auth_login_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/auth/boot": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Boot Session
         * @description Return the shell boot payload for the authenticated session.
         */
        get: operations["boot_session_api_auth_boot_get"];
        put?: never;
        /**
         * Boot Info
         * @description Authenticate and return the complete permission-scoped shell boot.
         */
        post: operations["boot_info_api_auth_boot_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/auth/refresh": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Refresh Token
         * @description Rotate the refresh cookie and issue a new access token.
         */
        post: operations["refresh_token_api_auth_refresh_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/auth/logout": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Logout
         * @description Revoke the session behind the refresh cookie and clear the cookie.
         */
        post: operations["logout_api_auth_logout_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/auth/validate": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Validate Token
         * @description Return the user behind the current access token.
         */
        get: operations["validate_token_api_auth_validate_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/auth/me": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Auth Me
         * @description Return the authenticated user.
         */
        get: operations["auth_me_api_auth_me_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/workflow/{entity}/transitions": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Get Workflow Transitions
         * @description Get available workflow transitions for an entity.
         *     Returns transitions available from the current state.
         */
        get: operations["get_workflow_transitions_api_workflow__entity__transitions_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/workflow/states": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * List States
         * @description List workflow states available to a workflow manager.
         */
        get: operations["list_states_api_workflow_states_get"];
        put?: never;
        /**
         * Create State
         * @description Create a workflow state available to managed workspaces.
         */
        post: operations["create_state_api_workflow_states_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/workflow/states/{state_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        /**
         * Update State
         * @description Update a global workflow state.
         */
        put: operations["update_state_api_workflow_states__state_id__put"];
        post?: never;
        /**
         * Delete State
         * @description Delete a global workflow state. Fails if referenced by any workflow.
         */
        delete: operations["delete_state_api_workflow_states__state_id__delete"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/workflow/actions": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * List Actions
         * @description List workflow actions available to a workflow manager.
         */
        get: operations["list_actions_api_workflow_actions_get"];
        put?: never;
        /**
         * Create Action
         * @description Create a workflow action available to managed workspaces.
         */
        post: operations["create_action_api_workflow_actions_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/workflow/actions/{action_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        /**
         * Update Action
         * @description Update a global workflow action.
         */
        put: operations["update_action_api_workflow_actions__action_id__put"];
        post?: never;
        /**
         * Delete Action
         * @description Delete a global workflow action. Fails if referenced by any workflow transition.
         */
        delete: operations["delete_action_api_workflow_actions__action_id__delete"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/workflow": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * List Workflows
         * @description List workflows available to the selected workflow manager scope.
         */
        get: operations["list_workflows_api_workflow_get"];
        put?: never;
        /**
         * Create Workflow
         * @description Create a workflow in the selected workspace, or a legacy global workflow.
         */
        post: operations["create_workflow_api_workflow_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/workflow/{workflow_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Get Workflow
         * @description Get workflow with states and transitions.
         */
        get: operations["get_workflow_api_workflow__workflow_id__get"];
        /**
         * Update Workflow
         * @description Update a workflow. Replaces state_links/transitions if provided.
         */
        put: operations["update_workflow_api_workflow__workflow_id__put"];
        post?: never;
        /**
         * Delete Workflow
         * @description Delete a workflow (cascades to state_links and transitions).
         */
        delete: operations["delete_workflow_api_workflow__workflow_id__delete"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/workflow/by-entity/{target_entity}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Get Workflow By Entity
         * @description Get the selected workspace's workflow for an entity.
         */
        get: operations["get_workflow_by_entity_api_workflow_by_entity__target_entity__get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/workflow/{workflow_id}/states": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Add State To Workflow
         * @description Add a global state to a workflow.
         */
        post: operations["add_state_to_workflow_api_workflow__workflow_id__states_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/workflow/{workflow_id}/states/{state_link_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        /**
         * Update State Link
         * @description Update a state link.
         */
        put: operations["update_state_link_api_workflow__workflow_id__states__state_link_id__put"];
        post?: never;
        /**
         * Remove State From Workflow
         * @description Remove a state link from a workflow (does not delete the global state).
         */
        delete: operations["remove_state_from_workflow_api_workflow__workflow_id__states__state_link_id__delete"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/workflow/{workflow_id}/states/{state_link_id}/set-initial": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        /**
         * Set Initial State
         * @description Set a state as the initial state for a workflow.
         */
        put: operations["set_initial_state_api_workflow__workflow_id__states__state_link_id__set_initial_put"];
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/workflow/{workflow_id}/layout": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        /**
         * Update Workflow Layout
         * @description Update layout (positions) for all state links in a workflow.
         */
        put: operations["update_workflow_layout_api_workflow__workflow_id__layout_put"];
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/workflow/{workflow_id}/transitions": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Add Transition To Workflow
         * @description Add a transition to a workflow.
         */
        post: operations["add_transition_to_workflow_api_workflow__workflow_id__transitions_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/workflow/{workflow_id}/transitions/{transition_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        /**
         * Update Transition
         * @description Update a transition.
         */
        put: operations["update_transition_api_workflow__workflow_id__transitions__transition_id__put"];
        post?: never;
        /**
         * Remove Transition From Workflow
         * @description Remove a transition from a workflow.
         */
        delete: operations["remove_transition_from_workflow_api_workflow__workflow_id__transitions__transition_id__delete"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/workflow/{workflow_id}/transitions/{transition_id}/visual-config": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        /**
         * Update Transition Visual Config
         * @description Update visual config (handle routing, edge style) for a transition.
         */
        put: operations["update_transition_visual_config_api_workflow__workflow_id__transitions__transition_id__visual_config_put"];
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/import-export/{entity}/template": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Download Template */
        get: operations["download_template_api_import_export__entity__template_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/import-export/{entity}/validate": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Validate Import */
        post: operations["validate_import_api_import_export__entity__validate_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/import-export/{entity}/validate/sheets": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Validate Import Sheets */
        post: operations["validate_import_sheets_api_import_export__entity__validate_sheets_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/import-export/{entity}/execute": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Execute Import */
        post: operations["execute_import_api_import_export__entity__execute_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/import-export/{entity}/execute/sheets": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Execute Import Sheets */
        post: operations["execute_import_sheets_api_import_export__entity__execute_sheets_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/import-export/{entity}/export": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Export Entity */
        get: operations["export_entity_api_import_export__entity__export_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/import-export/{entity}/exportable-fields": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Get Exportable Fields */
        get: operations["get_exportable_fields_api_import_export__entity__exportable_fields_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/import-export/{entity}/export-custom": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Export Entity Custom */
        post: operations["export_entity_custom_api_import_export__entity__export_custom_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/admin/meta/user": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Get User Metadata
         * @description Get metadata for User entity.
         */
        get: operations["get_user_metadata_api_admin_meta_user_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/admin/users": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * List Users
         * @description List users with their roles and pagination.
         */
        get: operations["list_users_api_admin_users_get"];
        put?: never;
        /**
         * Create User
         * @description Create a new user.
         */
        post: operations["create_user_api_admin_users_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/admin/users/{user_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        /**
         * Update User
         * @description Update a user.
         */
        put: operations["update_user_api_admin_users__user_id__put"];
        post?: never;
        /**
         * Delete User
         * @description Delete a user.
         */
        delete: operations["delete_user_api_admin_users__user_id__delete"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/admin/users/{user_id}/roles": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Assign Role To User
         * @description Assign a role to a user.
         */
        post: operations["assign_role_to_user_api_admin_users__user_id__roles_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/admin/users/{user_id}/roles/{role_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Add Role To User
         * @description Assign a role to a user.
         */
        post: operations["add_role_to_user_api_admin_users__user_id__roles__role_id__post"];
        /**
         * Remove Role From User
         * @description Remove a role from a user.
         */
        delete: operations["remove_role_from_user_api_admin_users__user_id__roles__role_id__delete"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/admin/meta/role": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Get Role Metadata
         * @description Get metadata for Role entity.
         */
        get: operations["get_role_metadata_api_admin_meta_role_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/admin/roles": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * List Roles
         * @description List all roles with their permissions.
         */
        get: operations["list_roles_api_admin_roles_get"];
        put?: never;
        /**
         * Create Role
         * @description Create a new role.
         */
        post: operations["create_role_api_admin_roles_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/admin/roles/{role_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        /**
         * Update Role
         * @description Update a role.
         */
        put: operations["update_role_api_admin_roles__role_id__put"];
        post?: never;
        /**
         * Delete Role
         * @description Delete a role.
         */
        delete: operations["delete_role_api_admin_roles__role_id__delete"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/admin/permissions/entities": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Get Entities By Module
         * @description Get all entities grouped by module for permission management.
         */
        get: operations["get_entities_by_module_api_admin_permissions_entities_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/admin/permissions/matrix": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Get Permission Matrix
         * @description Get permission matrix for all roles and entities.
         */
        get: operations["get_permission_matrix_api_admin_permissions_matrix_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/admin/permissions/role/{role_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Get Role Permissions
         * @description Get all permissions for a specific role.
         */
        get: operations["get_role_permissions_api_admin_permissions_role__role_id__get"];
        /**
         * Update Role Permissions
         * @description Update all permissions for a specific role.
         */
        put: operations["update_role_permissions_api_admin_permissions_role__role_id__put"];
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/admin/permissions/set": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Set Permission
         * @description Set permission for a role on an entity.
         */
        post: operations["set_permission_api_admin_permissions_set_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/admin/users/permissions/set": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Set User Permission
         * @description Set permission for a user on an entity by updating their primary role.
         */
        post: operations["set_user_permission_api_admin_users_permissions_set_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/admin/ordering/modules": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        /**
         * Update Module Order
         * @description Update the display order of modules.
         */
        put: operations["update_module_order_api_admin_ordering_modules_put"];
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/admin/ordering/entities": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Get Module Entities
         * @description Get entities for a specific module with their current order.
         */
        get: operations["get_module_entities_api_admin_ordering_entities_get"];
        /**
         * Update Entity Order
         * @description Update the display order of entities within a module.
         */
        put: operations["update_entity_order_api_admin_ordering_entities_put"];
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/admin/admin/sessions": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Admin List Sessions
         * @description List all sessions (admin).
         */
        get: operations["admin_list_sessions_api_admin_admin_sessions_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/admin/admin/sessions/me": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Admin My Sessions
         * @description List current user's own active sessions.
         */
        get: operations["admin_my_sessions_api_admin_admin_sessions_me_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/admin/admin/sessions/{session_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        post?: never;
        /**
         * Admin Revoke Session
         * @description Revoke a specific session (admin or session owner).
         */
        delete: operations["admin_revoke_session_api_admin_admin_sessions__session_id__delete"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/admin/admin/sessions/user/{user_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        post?: never;
        /**
         * Admin Revoke User Sessions
         * @description Revoke all active sessions for a user (admin-only).
         */
        delete: operations["admin_revoke_user_sessions_api_admin_admin_sessions_user__user_id__delete"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/admin/admin/api-keys": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Admin List Api Keys
         * @description List API keys.  Admins see all keys; regular users see only their own.
         */
        get: operations["admin_list_api_keys_api_admin_admin_api_keys_get"];
        put?: never;
        /**
         * Admin Create Api Key
         * @description Create a new API key.  The raw token is returned exactly once.
         */
        post: operations["admin_create_api_key_api_admin_admin_api_keys_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/admin/admin/api-keys/{key_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        post?: never;
        /**
         * Admin Revoke Api Key
         * @description Revoke (deactivate) an API key.  Admins can revoke any key.
         */
        delete: operations["admin_revoke_api_key_api_admin_admin_api_keys__key_id__delete"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/profile": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Get Profile
         * @description Get the current user's profile.
         */
        get: operations["get_profile_api_profile_get"];
        /**
         * Update Profile
         * @description Update the current user's profile.
         */
        put: operations["update_profile_api_profile_put"];
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/profile/password": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        /**
         * Update Password
         * @description Update the current user's password.
         */
        put: operations["update_password_api_profile_password_put"];
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/setup/status": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Setup Status
         * @description Check whether the system already has users (setup complete) or not.
         */
        get: operations["setup_status_api_setup_status_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/setup/create-admin": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Create Admin
         * @description Create the first administrator account.
         *     Only works on a fresh system (no users exist).
         *     Optionally seeds all reference data in the same request.
         *     Requires the SETUP_TOKEN from the environment in the X-Setup-Token header.
         */
        post: operations["create_admin_api_setup_create_admin_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/system/users/resolve-display-names": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Resolve User Display Names
         * @description Resolve user IDs to display names (full_name or username).
         *
         *     Used for displaying created_by and last_modified_by fields in the UI.
         *
         *     Query param: user_ids - comma-separated list of user IDs (e.g., "usr-001,usr-002")
         *
         *     Returns: {user_id: display_name} mapping
         */
        get: operations["resolve_user_display_names_api_system_users_resolve_display_names_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/health": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Health Check
         * @description Aggregate health: checks DB (and cache if configured).
         */
        get: operations["health_check_api_health_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/health/db": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Health Db
         * @description Database-only connectivity probe.
         */
        get: operations["health_db_api_health_db_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/health/cache": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Health Cache
         * @description Cache connectivity probe (no-op if cache is not configured).
         */
        get: operations["health_cache_api_health_cache_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/version": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Version Info
         * @description Return application version and runtime environment.
         */
        get: operations["version_info_api_version_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/attachments/{entity}/{record_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * System List Attachments
         * @description List all attachments for the given entity record.
         */
        get: operations["system_list_attachments_api_attachments__entity___record_id__get"];
        put?: never;
        /**
         * System Upload Attachment
         * @description Upload a file attachment to the given entity record.
         */
        post: operations["system_upload_attachment_api_attachments__entity___record_id__post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/attachments/{entity}/{record_id}/{attachment_id}/download": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * System Download Attachment
         * @description Download a specific attachment as a file.
         */
        get: operations["system_download_attachment_api_attachments__entity___record_id___attachment_id__download_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/attachments/{entity}/{record_id}/{attachment_id}/view": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * System View Attachment
         * @description Serve a specific attachment inline (for browser/canvas rendering).
         */
        get: operations["system_view_attachment_api_attachments__entity___record_id___attachment_id__view_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/attachments/{entity}/{record_id}/{attachment_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        post?: never;
        /**
         * System Delete Attachment
         * @description Delete a specific attachment (file + DB record).
         */
        delete: operations["system_delete_attachment_api_attachments__entity___record_id___attachment_id__delete"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/feature-flags": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * List Feature Flags
         * @description Return all registered feature flags and their current values.
         */
        get: operations["list_feature_flags_api_feature_flags_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/feature-flags/{key}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Get Feature Flag
         * @description Return the value of a single feature flag by its key.
         */
        get: operations["get_feature_flag_api_feature_flags__key__get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/audit-log": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * List Audit Log
         * @description Paginated audit log viewer (admin-only).
         */
        get: operations["list_audit_log_api_audit_log_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/audit-log/{log_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Get Audit Log Entry
         * @description Fetch a single audit log entry with full before/after snapshots.
         */
        get: operations["get_audit_log_entry_api_audit_log__log_id__get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/notifications/catalog": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Notification Catalog
         * @description List all subscribable event types.
         */
        get: operations["notification_catalog_api_notifications_catalog_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/notifications/subscriptions/me": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * My Notification Subscriptions
         * @description List the current user's active notification subscriptions.
         */
        get: operations["my_notification_subscriptions_api_notifications_subscriptions_me_get"];
        put?: never;
        /**
         * Subscribe Notifications
         * @description Subscribe to a notification event.
         */
        post: operations["subscribe_notifications_api_notifications_subscriptions_me_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/notifications/subscriptions/me/{subscription_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        post?: never;
        /**
         * Unsubscribe Notifications
         * @description Unsubscribe from a notification event.
         */
        delete: operations["unsubscribe_notifications_api_notifications_subscriptions_me__subscription_id__delete"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/email/send-test": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Send Test Email
         * @description Send a test email to verify SMTP configuration.
         */
        post: operations["send_test_email_api_email_send_test_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/email/notify": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Send Record Notification
         * @description Send an email notification about a specific entity record.
         *     Fetches the record from the database and formats it into an email.
         */
        post: operations["send_record_notification_api_email_notify_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/email/send-custom": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Send Custom Email
         * @description Send a fully custom email.
         */
        post: operations["send_custom_email_api_email_send_custom_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/settings/branding": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Get Branding Settings */
        get: operations["get_branding_settings_api_settings_branding_get"];
        /** Update Branding Settings */
        put: operations["update_branding_settings_api_settings_branding_put"];
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/settings/branding/logo": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Upload Branding Logo */
        post: operations["upload_branding_logo_api_settings_branding_logo_post"];
        /** Delete Branding Logo */
        delete: operations["delete_branding_logo_api_settings_branding_logo_delete"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/audit-ledger/audit-logs": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** List Audit Logs */
        get: operations["list_audit_logs_api_audit_ledger_audit_logs_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/audit-ledger/audit-logs/report": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Audit Log Report */
        get: operations["audit_log_report_api_audit_ledger_audit_logs_report_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/audit-ledger/ledger": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** List Ledger */
        get: operations["list_ledger_api_audit_ledger_ledger_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/audit-ledger/ledger/report": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Ledger Report */
        get: operations["ledger_report_api_audit_ledger_ledger_report_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/project-tasks/projects/{project_id}/member-candidates": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** List Project Member Candidates */
        get: operations["list_project_member_candidates_api_project_tasks_projects__project_id__member_candidates_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/project-tasks/my-tasks": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * List My Tasks
         * @description Return tasks for the signed-in user or one or more scoped assignees.
         */
        get: operations["list_my_tasks_api_project_tasks_my_tasks_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/project-tasks/tasks": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * List Tasks
         * @description Row-scoped task page. Each row carries its assignee and deliverable.
         */
        get: operations["list_tasks_api_project_tasks_tasks_get"];
        put?: never;
        /** Create Task */
        post: operations["create_task_api_project_tasks_tasks_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/project-tasks/projects": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** List Projects */
        get: operations["list_projects_api_project_tasks_projects_get"];
        put?: never;
        /**
         * Create Project
         * @description Create a project in the caller's workspace context.
         */
        post: operations["create_project_api_project_tasks_projects_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/project-tasks/projects/{project_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Get Project */
        get: operations["get_project_api_project_tasks_projects__project_id__get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        /** Update Project */
        patch: operations["update_project_api_project_tasks_projects__project_id__patch"];
        trace?: never;
    };
    "/api/project-tasks/tasks/{task_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Get Task
         * @description One task the caller can see under row scope.
         */
        get: operations["get_task_api_project_tasks_tasks__task_id__get"];
        put?: never;
        post?: never;
        /** Delete Task */
        delete: operations["delete_task_api_project_tasks_tasks__task_id__delete"];
        options?: never;
        head?: never;
        /**
         * Update Task
         * @description Edit task fields. Status changes use the workflow route; pay fields are not editable here.
         */
        patch: operations["update_task_api_project_tasks_tasks__task_id__patch"];
        trace?: never;
    };
    "/api/project-tasks/tasks/{task_id}/assign": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Assign Task */
        post: operations["assign_task_api_project_tasks_tasks__task_id__assign_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/project-tasks/tasks/{task_id}/assignments": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** List Task Assignments */
        get: operations["list_task_assignments_api_project_tasks_tasks__task_id__assignments_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/project-tasks/tasks/{task_id}/submissions": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * List Task Submissions
         * @description Every submission on a task, newest version first, for the task's visible assignees.
         */
        get: operations["list_task_submissions_api_project_tasks_tasks__task_id__submissions_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/project-tasks/tasks/{task_id}/deliverable": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Get Task Deliverable
         * @description Return the task's current deliverable (link or text) for any viewer.
         */
        get: operations["get_task_deliverable_api_project_tasks_tasks__task_id__deliverable_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/project-tasks/submissions": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Create Submission */
        post: operations["create_submission_api_project_tasks_submissions_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/project-tasks/submissions/{submission_id}/approve": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Approve Submission */
        post: operations["approve_submission_api_project_tasks_submissions__submission_id__approve_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/project-tasks/eligibility": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * List Task Eligibility
         * @description Employee and task-type pairs the employee is assigned to (for filtering).
         */
        get: operations["list_task_eligibility_api_project_tasks_eligibility_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/project-tasks/task-types": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** List Task Types */
        get: operations["list_task_types_api_project_tasks_task_types_get"];
        put?: never;
        /** Create Task Type */
        post: operations["create_task_type_api_project_tasks_task_types_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/project-tasks/task-types/{task_type_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        /** Update Task Type */
        patch: operations["update_task_type_api_project_tasks_task_types__task_type_id__patch"];
        trace?: never;
    };
    "/api/project-tasks/task-categories": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** List Task Categories */
        get: operations["list_task_categories_api_project_tasks_task_categories_get"];
        put?: never;
        /** Create Task Category */
        post: operations["create_task_category_api_project_tasks_task_categories_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/project-tasks/task-categories/{category_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        /** Update Task Category */
        patch: operations["update_task_category_api_project_tasks_task_categories__category_id__patch"];
        trace?: never;
    };
    "/api/project-tasks/projects/{project_id}/members": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** List Project Members */
        get: operations["list_project_members_api_project_tasks_projects__project_id__members_get"];
        put?: never;
        /** Add Project Member */
        post: operations["add_project_member_api_project_tasks_projects__project_id__members_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/project-tasks/project-members/{member_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        post?: never;
        /** Remove Project Member */
        delete: operations["remove_project_member_api_project_tasks_project_members__member_id__delete"];
        options?: never;
        head?: never;
        /** Update Project Member */
        patch: operations["update_project_member_api_project_tasks_project_members__member_id__patch"];
        trace?: never;
    };
    "/api/project-tasks/tasks/{task_id}/links": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** List Task Links */
        get: operations["list_task_links_api_project_tasks_tasks__task_id__links_get"];
        put?: never;
        /** Add Task Link */
        post: operations["add_task_link_api_project_tasks_tasks__task_id__links_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/project-tasks/task-links/{link_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        /** Update Task Link */
        patch: operations["update_task_link_api_project_tasks_task_links__link_id__patch"];
        trace?: never;
    };
    "/api/workspaces": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** List Workspaces */
        get: operations["list_workspaces_api_workspaces_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/workspaces/context": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Get Workspace Context */
        get: operations["get_workspace_context_api_workspaces_context_get"];
        put?: never;
        /** Select Workspace Context */
        post: operations["select_workspace_context_api_workspaces_context_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/workspaces/directory": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * List Project User Directory
         * @description List/search users, optionally scoped to active members of a project.
         */
        get: operations["list_project_user_directory_api_workspaces_directory_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/workspaces/hr-directory": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** List Hr User Directory */
        get: operations["list_hr_user_directory_api_workspaces_hr_directory_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/workspaces/{workspace_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        /** Update Workspace */
        patch: operations["update_workspace_api_workspaces__workspace_id__patch"];
        trace?: never;
    };
    "/api/workspaces/{workspace_id}/teams": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** List Workspace Teams */
        get: operations["list_workspace_teams_api_workspaces__workspace_id__teams_get"];
        put?: never;
        /** Create Workspace Team */
        post: operations["create_workspace_team_api_workspaces__workspace_id__teams_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/workspaces/{workspace_id}/memberships": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** List Workspace Memberships */
        get: operations["list_workspace_memberships_api_workspaces__workspace_id__memberships_get"];
        put?: never;
        /** Assign Workspace Membership */
        post: operations["assign_workspace_membership_api_workspaces__workspace_id__memberships_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/workspaces/{workspace_id}/memberships/{membership_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        post?: never;
        /** Remove Workspace Membership */
        delete: operations["remove_workspace_membership_api_workspaces__workspace_id__memberships__membership_id__delete"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/departments": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** List Departments */
        get: operations["list_departments_api_departments_get"];
        put?: never;
        /** Create Department */
        post: operations["create_department_api_departments_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/departments/{department_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        /** Update Department */
        patch: operations["update_department_api_departments__department_id__patch"];
        trace?: never;
    };
    "/api/planner/events/{event_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        post?: never;
        /** Cancel Planner Event */
        delete: operations["cancel_planner_event_api_planner_events__event_id__delete"];
        options?: never;
        head?: never;
        /** Update Planner Event */
        patch: operations["update_planner_event_api_planner_events__event_id__patch"];
        trace?: never;
    };
    "/api/planner/activities": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** List Planner Activities */
        get: operations["list_planner_activities_api_planner_activities_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/planner/events": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Create Planner Event */
        post: operations["create_planner_event_api_planner_events_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/planner/activities/summary": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * List Foreign Schedule Summary
         * @description Return coordination-only schedule projections outside supervisor workspaces.
         */
        get: operations["list_foreign_schedule_summary_api_planner_activities_summary_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/planner/series": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Create Schedule Series */
        post: operations["create_schedule_series_api_planner_series_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/planner/resources": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** List Workspace Resources */
        get: operations["list_workspace_resources_api_planner_resources_get"];
        put?: never;
        /** Create Workspace Resource */
        post: operations["create_workspace_resource_api_planner_resources_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/planner/resources/{resource_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        /** Update Workspace Resource */
        patch: operations["update_workspace_resource_api_planner_resources__resource_id__patch"];
        trace?: never;
    };
    "/api/planner/bookings": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Create Resource Booking */
        post: operations["create_resource_booking_api_planner_bookings_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/planner/occurrences/{occurrence_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        /** Update Schedule Occurrence */
        patch: operations["update_schedule_occurrence_api_planner_occurrences__occurrence_id__patch"];
        trace?: never;
    };
    "/api/planner/bookings/{booking_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        post?: never;
        /** Cancel Resource Booking */
        delete: operations["cancel_resource_booking_api_planner_bookings__booking_id__delete"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/payroll/task-types": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * List Payroll Task Types
         * @description List the global task type catalog with each type's employee-rate count.
         */
        get: operations["list_payroll_task_types_api_payroll_task_types_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/payroll/rates": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** List Employee Rates */
        get: operations["list_employee_rates_api_payroll_rates_get"];
        put?: never;
        /** Create Employee Rate */
        post: operations["create_employee_rate_api_payroll_rates_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/payroll/rate-options": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Employee Rate Options */
        get: operations["employee_rate_options_api_payroll_rate_options_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/payroll/rates/{rate_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        /** Update Employee Rate */
        put: operations["update_employee_rate_api_payroll_rates__rate_id__put"];
        post?: never;
        /** Delete Employee Rate */
        delete: operations["delete_employee_rate_api_payroll_rates__rate_id__delete"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/payroll/hr/summary": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Get Hr Payroll Summary */
        get: operations["get_hr_payroll_summary_api_payroll_hr_summary_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/payroll/hr/periods/overview": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Get Hr Payroll Periods Overview
         * @description Return paginated period summaries plus workflow totals for HR.
         */
        get: operations["get_hr_payroll_periods_overview_api_payroll_hr_periods_overview_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/payroll/hr/tasks": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** List Hr Payroll Tasks */
        get: operations["list_hr_payroll_tasks_api_payroll_hr_tasks_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/payroll/hr/users/{user_id}/rates": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Get Employee Rate Breakdown */
        get: operations["get_employee_rate_breakdown_api_payroll_hr_users__user_id__rates_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/payroll/periods": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** List Payroll Periods */
        get: operations["list_payroll_periods_api_payroll_periods_get"];
        put?: never;
        /** Create Payroll Period */
        post: operations["create_payroll_period_api_payroll_periods_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/payroll/settings": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Get Payroll Settings */
        get: operations["get_payroll_settings_api_payroll_settings_get"];
        /** Update Payroll Settings */
        put: operations["update_payroll_settings_api_payroll_settings_put"];
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/payroll/periods/{period_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Get Payroll Period */
        get: operations["get_payroll_period_api_payroll_periods__period_id__get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/payroll/periods/{period_id}/preview": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Preview Payroll
         * @deprecated
         */
        get: operations["preview_payroll_api_payroll_periods__period_id__preview_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/payroll/periods/{period_id}/entries": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * List Payroll Period Entries
         * @deprecated
         */
        get: operations["list_payroll_period_entries_api_payroll_periods__period_id__entries_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/payroll/periods/{period_id}/entries/{entry_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Get Payroll Period Entry
         * @deprecated
         */
        get: operations["get_payroll_period_entry_api_payroll_periods__period_id__entries__entry_id__get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/payroll/entries/{payroll_entry_id}/line-items": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * List Payroll Entry Line Items
         * @deprecated
         * @description Return payroll line items with task details for HR review.
         */
        get: operations["list_payroll_entry_line_items_api_payroll_entries__payroll_entry_id__line_items_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/payroll/periods/generate": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Generate Payroll */
        post: operations["generate_payroll_api_payroll_periods_generate_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/payroll/periods/{period_id}/approve": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Approve Payroll Period */
        post: operations["approve_payroll_period_api_payroll_periods__period_id__approve_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/payroll/my-invoices": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * List My Payroll Invoices
         * @deprecated
         */
        get: operations["list_my_payroll_invoices_api_payroll_my_invoices_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/payroll/entries/{payroll_entry_id}/approve": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Approve Payroll Entry
         * @deprecated
         */
        post: operations["approve_payroll_entry_api_payroll_entries__payroll_entry_id__approve_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/payroll/entries/{payroll_entry_id}/rates": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        /**
         * Adjust Payroll Entry Rates
         * @deprecated
         */
        put: operations["adjust_payroll_entry_rates_api_payroll_entries__payroll_entry_id__rates_put"];
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/payroll/entries/{payroll_entry_id}/pay": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Pay Payroll Entry
         * @deprecated
         */
        post: operations["pay_payroll_entry_api_payroll_entries__payroll_entry_id__pay_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/payroll/periods/{payroll_period_id}/employees": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Payroll Period Attendance Employees */
        get: operations["payroll_period_attendance_employees"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/payroll/periods/{payroll_period_id}/employees/{user_id}/attendance": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Payroll Employee Period Attendance */
        get: operations["payroll_employee_period_attendance"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/payroll/periods/{payroll_period_id}/employees/{user_id}/attendance/approve": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Payroll Approve Employee Period Attendance */
        post: operations["payroll_approve_employee_period_attendance"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/payroll/attendance/corrections/{correction_id}/decision": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Payroll Review Attendance Correction */
        post: operations["payroll_review_attendance_correction"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/payroll/my-payslips": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** List My Payslips */
        get: operations["list_my_payslips_api_payroll_my_payslips_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/payroll/periods/{period_id}/lock": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Lock Period */
        post: operations["lock_period_api_payroll_periods__period_id__lock_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/payroll/periods/{period_id}/runs": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** List Runs */
        get: operations["list_runs_api_payroll_periods__period_id__runs_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/payroll/runs/{run_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Get Run */
        get: operations["get_run_api_payroll_runs__run_id__get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/payroll/runs/{run_id}/dtr": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Get Dtr */
        get: operations["get_dtr_api_payroll_runs__run_id__dtr_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/payroll/runs/{run_id}/dtr/adjustments": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Add Adjustment */
        post: operations["add_adjustment_api_payroll_runs__run_id__dtr_adjustments_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/payroll/runs/{run_id}/dtr/approve": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Approve Dtr */
        post: operations["approve_dtr_api_payroll_runs__run_id__dtr_approve_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/payroll/runs/{run_id}/tasks": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Get Tasks */
        get: operations["get_tasks_api_payroll_runs__run_id__tasks_get"];
        /** Set Tasks */
        put: operations["set_tasks_api_payroll_runs__run_id__tasks_put"];
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/payroll/runs/{run_id}/final": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Get Final */
        get: operations["get_final_api_payroll_runs__run_id__final_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/payroll/runs/{run_id}/lines": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Add Override */
        post: operations["add_override_api_payroll_runs__run_id__lines_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/payroll/runs/{run_id}/lines/{line_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        /** Update Override */
        put: operations["update_override_api_payroll_runs__run_id__lines__line_id__put"];
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/payroll/runs/{run_id}/approve": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Approve Run */
        post: operations["approve_run_api_payroll_runs__run_id__approve_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/payroll/runs/{run_id}/tasks/carry-over": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Carry Over */
        post: operations["carry_over_api_payroll_runs__run_id__tasks_carry_over_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/payroll/periods/{period_id}/mark-paid": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Mark Paid */
        post: operations["mark_paid_api_payroll_periods__period_id__mark_paid_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/payroll/employees/{employee_id}/profile": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        /** Update Employee Profile */
        put: operations["update_employee_profile_api_payroll_employees__employee_id__profile_put"];
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/payroll/employees": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** List Employee Pay Profiles */
        get: operations["list_employee_pay_profiles_api_payroll_employees_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/attendance/today": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Get Today */
        get: operations["get_today_api_attendance_today_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/attendance/mine": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** List Mine */
        get: operations["list_mine_api_attendance_mine_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/attendance/{record_id}/correction-requests": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Request Correction */
        post: operations["request_correction_api_attendance__record_id__correction_requests_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/attendance/correction-requests/mine": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** List My Corrections */
        get: operations["list_my_corrections_api_attendance_correction_requests_mine_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/attendance/hr/corrections/pending": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** List Pending Corrections */
        get: operations["list_pending_corrections_api_attendance_hr_corrections_pending_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/attendance/hr/corrections/{correction_id}/decision": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Review Correction */
        post: operations["review_correction_api_attendance_hr_corrections__correction_id__decision_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/attendance/hr/payroll-periods/{payroll_period_id}/employees": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** List Period Attendance Employees */
        get: operations["list_period_attendance_employees_api_attendance_hr_payroll_periods__payroll_period_id__employees_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/attendance/hr/payroll-periods/{payroll_period_id}/employees/{user_id}/records": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** List Employee Period Attendance */
        get: operations["list_employee_period_attendance_api_attendance_hr_payroll_periods__payroll_period_id__employees__user_id__records_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/attendance/hr/payroll-periods/{payroll_period_id}/employees/{user_id}/approve": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Approve Employee Period Attendance */
        post: operations["approve_employee_period_attendance_api_attendance_hr_payroll_periods__payroll_period_id__employees__user_id__approve_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/attendance/time-in": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Time In */
        post: operations["time_in_api_attendance_time_in_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/attendance/time-out": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Time Out */
        post: operations["time_out_api_attendance_time_out_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/attendance/hr/pending": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** List Pending */
        get: operations["list_pending_api_attendance_hr_pending_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/attendance/hr/{record_id}/decision": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Review Record */
        post: operations["review_record_api_attendance_hr__record_id__decision_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/utils/links": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** List Short Links */
        get: operations["list_short_links_api_utils_links_get"];
        put?: never;
        /** Create Short Link */
        post: operations["create_short_link_api_utils_links_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/utils/links/{link_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Get Short Link */
        get: operations["get_short_link_api_utils_links__link_id__get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        /** Update Short Link */
        patch: operations["update_short_link_api_utils_links__link_id__patch"];
        trace?: never;
    };
    "/api/utils/go/{slug}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Redirect Short Link */
        get: operations["redirect_short_link_api_utils_go__slug__get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/utils/qr/generate": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Generate Qr */
        post: operations["generate_qr_api_utils_qr_generate_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/utils/qr": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** List Qr Codes */
        get: operations["list_qr_codes_api_utils_qr_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/utils/qr/{qr_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Get Qr Code */
        get: operations["get_qr_code_api_utils_qr__qr_id__get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/utils/qr/{qr_id}/download": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Download Qr */
        get: operations["download_qr_api_utils_qr__qr_id__download_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/integrations/bahandi/v1/artists/{artist_id}/feed": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Get Artist Feed */
        get: operations["get_artist_feed_api_integrations_bahandi_v1_artists__artist_id__feed_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/integrations/bahandi/v1/credentials/{artist_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Create Feed Credential */
        post: operations["create_feed_credential_api_integrations_bahandi_v1_credentials__artist_id__post"];
        /** Delete Feed Credential */
        delete: operations["delete_feed_credential_api_integrations_bahandi_v1_credentials__artist_id__delete"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/integrations/bahandi/v1/press-outbox/process": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Run Press Outbox */
        post: operations["run_press_outbox_api_integrations_bahandi_v1_press_outbox_process_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/integrations/bahandi/v1/press-outbox": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** List Press Outbox */
        get: operations["list_press_outbox_api_integrations_bahandi_v1_press_outbox_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/integrations/bahandi/v1/press-outbox/{outbox_id}/retry": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Retry Press Outbox */
        post: operations["retry_press_outbox_api_integrations_bahandi_v1_press_outbox__outbox_id__retry_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/inventory/items": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** List Items */
        get: operations["list_items_api_inventory_items_get"];
        put?: never;
        /** Create Item */
        post: operations["create_item_api_inventory_items_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/inventory/items/reorder-alerts": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** List Reorder Alerts */
        get: operations["list_reorder_alerts_api_inventory_items_reorder_alerts_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/inventory/items/{item_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        /** Update Item */
        put: operations["update_item_api_inventory_items__item_id__put"];
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/inventory/items/{item_id}/opening-balance": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Opening Balance */
        post: operations["opening_balance_api_inventory_items__item_id__opening_balance_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/inventory/groups": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** List Groups */
        get: operations["list_groups_api_inventory_groups_get"];
        put?: never;
        /** Create Group */
        post: operations["create_group_api_inventory_groups_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/inventory/groups/{group_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        /** Update Group */
        put: operations["update_group_api_inventory_groups__group_id__put"];
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/inventory/purchase-requests": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** List Requests */
        get: operations["list_requests_api_inventory_purchase_requests_get"];
        put?: never;
        /** Create Request */
        post: operations["create_request_api_inventory_purchase_requests_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/inventory/purchase-requests/{request_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Get Request */
        get: operations["get_request_api_inventory_purchase_requests__request_id__get"];
        /** Update Request */
        put: operations["update_request_api_inventory_purchase_requests__request_id__put"];
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/inventory/purchase-requests/{request_id}/action": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Request Action */
        post: operations["request_action_api_inventory_purchase_requests__request_id__action_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/inventory/receipts": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** List Receipts */
        get: operations["list_receipts_api_inventory_receipts_get"];
        put?: never;
        /** Create Receipt */
        post: operations["create_receipt_api_inventory_receipts_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/inventory/receipts/{receipt_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Get Receipt */
        get: operations["get_receipt_api_inventory_receipts__receipt_id__get"];
        /** Update Receipt */
        put: operations["update_receipt_api_inventory_receipts__receipt_id__put"];
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/inventory/receipts/{receipt_id}/action": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Receipt Action */
        post: operations["receipt_action_api_inventory_receipts__receipt_id__action_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/features/assistant/status": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Assistant Status */
        get: operations["assistant_status_api_features_assistant_status_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/features/assistant/usage": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Assistant Usage */
        get: operations["assistant_usage_api_features_assistant_usage_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/features/assistant/conversations": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** List Assistant Conversations */
        get: operations["list_assistant_conversations_api_features_assistant_conversations_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/features/assistant/conversations/{conversation_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Get Assistant Conversation */
        get: operations["get_assistant_conversation_api_features_assistant_conversations__conversation_id__get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/features/assistant/chat": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Assistant Chat */
        post: operations["assistant_chat_api_features_assistant_chat_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/features/search": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Global Search
         * @description Full-text search across all accessible entities.
         */
        get: operations["global_search_api_features_search_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/features/comments/{entity}/{record_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * List Comments
         * @description List all comments for a record (flat + threaded).
         */
        get: operations["list_comments_api_features_comments__entity___record_id__get"];
        put?: never;
        /**
         * Add Comment
         * @description Add a comment to a record.
         */
        post: operations["add_comment_api_features_comments__entity___record_id__post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/features/comments/{entity}/{record_id}/{comment_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        /**
         * Edit Comment
         * @description Edit an existing comment (own comment only).
         */
        put: operations["edit_comment_api_features_comments__entity___record_id___comment_id__put"];
        post?: never;
        /**
         * Delete Comment
         * @description Delete a comment (own comment, or admin).
         */
        delete: operations["delete_comment_api_features_comments__entity___record_id___comment_id__delete"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/features/favorites": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * List Favorites
         * @description List all pinned records for the current user.
         */
        get: operations["list_favorites_api_features_favorites_get"];
        put?: never;
        /**
         * Add Favorite
         * @description Pin a record.
         */
        post: operations["add_favorite_api_features_favorites_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/features/favorites/{entity}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * List Favorites By Entity
         * @description List favorites for the current user filtered to one entity type.
         */
        get: operations["list_favorites_by_entity_api_features_favorites__entity__get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/features/favorites/{favorite_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        post?: never;
        /**
         * Remove Favorite
         * @description Unpin a record.
         */
        delete: operations["remove_favorite_api_features_favorites__favorite_id__delete"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/features/tags": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * List Tags
         * @description List tags created by the current user.
         */
        get: operations["list_tags_api_features_tags_get"];
        put?: never;
        /**
         * Create Tag
         * @description Create a new tag.
         */
        post: operations["create_tag_api_features_tags_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/features/tags/{tag_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        post?: never;
        /**
         * Delete Tag
         * @description Delete a tag and all its record associations.
         */
        delete: operations["delete_tag_api_features_tags__tag_id__delete"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/features/tags/{tag_id}/apply/{entity}/{record_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Apply Tag
         * @description Apply a tag to an entity record.
         */
        post: operations["apply_tag_api_features_tags__tag_id__apply__entity___record_id__post"];
        /**
         * Remove Tag
         * @description Remove a tag from an entity record.
         */
        delete: operations["remove_tag_api_features_tags__tag_id__apply__entity___record_id__delete"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/features/tags/on/{entity}/{record_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Get Record Tags
         * @description Get all tags currently applied to a specific record.
         */
        get: operations["get_record_tags_api_features_tags_on__entity___record_id__get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/features/timeline/{entity}/{record_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Get Timeline
         * @description Unified chronological activity feed for a specific record.
         */
        get: operations["get_timeline_api_features_timeline__entity___record_id__get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/features/user-activity/track": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Track Activity
         * @description Track a user activity.
         *
         *     Args:
         *         activity_type: Type of activity (entity_view, page_visit, quick_create, admin_action)
         *         entity_name: Name of entity if applicable
         *         page_path: Route path if applicable
         *         page_label: Human-readable label for the page
         */
        post: operations["track_activity_api_features_user_activity_track_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/features/user-activity/batch": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Track Activities Batch
         * @description Track multiple user activities in a batch.
         *
         *     Args:
         *         body: Dictionary containing activities list
         */
        post: operations["track_activities_batch_api_features_user_activity_batch_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/features/user-activity/frequent-entities": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Get Frequent Entities
         * @description Get user's most frequently accessed entities.
         *
         *     Returns ranked list of entities based on visit frequency and recency.
         */
        get: operations["get_frequent_entities_api_features_user_activity_frequent_entities_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/features/user-activity/frequent-pages": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Get Frequent Pages
         * @description Get user's most frequently visited pages (non-entity pages).
         *
         *     Returns ranked list of pages based on visit frequency and recency.
         */
        get: operations["get_frequent_pages_api_features_user_activity_frequent_pages_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/features/user-activity/all-activities": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Get All Activities
         * @description Get all user activities with optional filtering.
         *
         *     Args:
         *         activity_type: Filter by activity type
         *         limit: Maximum number of results
         *         days_ago: Filter to activities from last N days
         */
        get: operations["get_all_activities_api_features_user_activity_all_activities_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/features/user-activity/recent-records": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Get Recent Records
         * @description Get latest records created by the user across all entities.
         *
         *     Args:
         *         limit: Maximum number of results
         */
        get: operations["get_recent_records_api_features_user_activity_recent_records_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/features/user-activity/home-data": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Get Home Data
         * @description Get all home page data in a single batch call.
         *
         *     Returns frequent entities, frequent pages, and recent records created by user.
         *
         *     Args:
         *         entities_limit: Maximum number of frequent entities
         *         pages_limit: Maximum number of frequent pages
         *         records_limit: Maximum number of recent records
         *         days_ago: Filter activities from last N days
         */
        get: operations["get_home_data_api_features_user_activity_home_data_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/features/user-settings/dashboard": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Get Dashboard Settings
         * @description Get current user's dashboard settings.
         */
        get: operations["get_dashboard_settings_api_features_user_settings_dashboard_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/features/user-settings/dashboard/preferences": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        /**
         * Update Dashboard Preferences
         * @description Update user's dashboard preferences.
         */
        put: operations["update_dashboard_preferences_api_features_user_settings_dashboard_preferences_put"];
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/features/user-settings/theme": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        /**
         * Update Theme
         * @description Update user's theme preference.
         */
        put: operations["update_theme_api_features_user_settings_theme_put"];
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/features/user-settings/dashboard-options": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Get Dashboard Options
         * @description Get available dashboard checkbox options for a dashboard.
         */
        get: operations["get_dashboard_options_api_features_user_settings_dashboard_options_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Root */
        get: operations["root__get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/health": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Health */
        get: operations["health_health_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
}
export type webhooks = Record<string, never>;
export interface components {
    schemas: {
        /** APIKeyCreate */
        APIKeyCreate: {
            /** Name */
            name: string;
            /** Expires At */
            expires_at?: string | null;
        };
        /** ActionCreate */
        ActionCreate: {
            /** Label */
            label: string;
        };
        /** ActionUpdate */
        ActionUpdate: {
            /** Label */
            label?: string | null;
        };
        /** AdjustPayrollRatesRequest */
        AdjustPayrollRatesRequest: {
            /** Changes */
            changes: components["schemas"]["PayrollRateChange"][];
            /** Reason */
            reason: string;
        };
        /** AdjustmentIn */
        AdjustmentIn: {
            /**
             * Work Date
             * Format: date
             */
            work_date: string;
            /**
             * Adjustment Type
             * @enum {string}
             */
            adjustment_type: "add_minutes" | "deduct_minutes" | "mark_present" | "mark_absent" | "approve_overtime" | "set_punch";
            /** Minutes */
            minutes?: number | null;
            /** Punch In */
            punch_in?: string | null;
            /** Punch Out */
            punch_out?: string | null;
            /** Reason */
            reason: string;
        };
        /** AnomalyRow */
        AnomalyRow: {
            /** Work Date */
            work_date: string;
            /** Code */
            code: string;
        };
        /** ApiEnvelope[List[RoleListItem]] */
        ApiEnvelope_List_RoleListItem__: {
            /**
             * Status
             * @enum {string}
             */
            status: "success" | "error";
            /** Message */
            message: string;
            /** Data */
            data?: components["schemas"]["RoleListItem"][] | null;
        };
        /** ApiEnvelope[NoneType] */
        ApiEnvelope_NoneType_: {
            /**
             * Status
             * @enum {string}
             */
            status: "success" | "error";
            /** Message */
            message: string;
            /** Data */
            data?: null;
        };
        /** ApiEnvelope[RoleRead] */
        ApiEnvelope_RoleRead_: {
            /**
             * Status
             * @enum {string}
             */
            status: "success" | "error";
            /** Message */
            message: string;
            data?: components["schemas"]["RoleRead"] | null;
        };
        /** ApiEnvelope[UserListPage] */
        ApiEnvelope_UserListPage_: {
            /**
             * Status
             * @enum {string}
             */
            status: "success" | "error";
            /** Message */
            message: string;
            data?: components["schemas"]["UserListPage"] | null;
        };
        /** ApiEnvelope[UserRead] */
        ApiEnvelope_UserRead_: {
            /**
             * Status
             * @enum {string}
             */
            status: "success" | "error";
            /** Message */
            message: string;
            data?: components["schemas"]["UserRead"] | null;
        };
        /** AssistantChatRequest */
        AssistantChatRequest: {
            /** Message */
            message: string;
            /** Conversation Id */
            conversation_id?: string | null;
            /** Confirmation Token */
            confirmation_token?: string | null;
        };
        /** AssistantChatResponse */
        AssistantChatResponse: {
            /**
             * Status
             * @default success
             * @constant
             */
            status: "success";
            data: components["schemas"]["AssistantChatResponseData"];
        };
        /** AssistantChatResponseData */
        AssistantChatResponseData: {
            /** Answer */
            answer: string;
            /** Conversation Id */
            conversation_id: string;
            /** Confirmation Token */
            confirmation_token?: string | null;
            pending_action?: components["schemas"]["AssistantPendingActionResponse"] | null;
            /** Usage */
            usage?: Record<string, never> | null;
            /** Provider Rate Limit */
            provider_rate_limit?: Record<string, never> | null;
        };
        /** AssistantConversationListResponse */
        AssistantConversationListResponse: {
            /**
             * Status
             * @default success
             * @constant
             */
            status: "success";
            /** Data */
            data: Record<string, never>;
        };
        /** AssistantConversationResponse */
        AssistantConversationResponse: {
            /**
             * Status
             * @default success
             * @constant
             */
            status: "success";
            /** Data */
            data: Record<string, never>;
        };
        /** AssistantPendingActionResponse */
        AssistantPendingActionResponse: {
            /** Label */
            label: string;
        };
        /** AssistantUsageResponse */
        AssistantUsageResponse: {
            /**
             * Status
             * @default success
             * @constant
             */
            status: "success";
            /** Data */
            data: Record<string, never>;
        };
        /** AttendanceCorrectionRead */
        AttendanceCorrectionRead: {
            /** Id */
            id: string;
            /** Attendance Record Id */
            attendance_record_id: string;
            /** User Id */
            user_id: string;
            /** Employee Name */
            employee_name?: string | null;
            /**
             * Work Date
             * Format: date
             */
            work_date: string;
            /**
             * Status
             * @enum {string}
             */
            status: "pending" | "approved" | "rejected";
            /** Reason */
            reason: string;
            /**
             * Started At
             * Format: date-time
             */
            started_at: string;
            /**
             * Ended At
             * Format: date-time
             */
            ended_at: string;
            /** Timezone */
            timezone: string;
            /** Reviewed By */
            reviewed_by?: string | null;
            /** Reviewed At */
            reviewed_at?: string | null;
            /** Review Note */
            review_note?: string | null;
        };
        /** AttendanceCorrectionWrite */
        AttendanceCorrectionWrite: {
            /**
             * Started At
             * Format: date-time
             */
            started_at: string;
            /**
             * Ended At
             * Format: date-time
             */
            ended_at: string;
            /** Reason */
            reason: string;
        };
        /** AttendanceEmployeeGroupRead */
        AttendanceEmployeeGroupRead: {
            /** User Id */
            user_id: string;
            /** Employee Name */
            employee_name: string;
            /** Record Count */
            record_count: number;
            /** Pending Count */
            pending_count: number;
            /** Correction Count */
            correction_count: number;
        };
        /** AttendancePeriodApprovalResult */
        AttendancePeriodApprovalResult: {
            /** Approved Count */
            approved_count: number;
            /** Approved Dtr Count */
            approved_dtr_count: number;
            /** Approved Correction Count */
            approved_correction_count: number;
            /** Records */
            records: components["schemas"]["AttendanceRecordRead"][];
        };
        /** AttendancePeriodApprovalWrite */
        AttendancePeriodApprovalWrite: {
            /** Records */
            records?: components["schemas"]["AttendancePeriodRowAdjustment"][];
            /** Reason */
            reason?: string | null;
        };
        /** AttendancePeriodRowAdjustment */
        AttendancePeriodRowAdjustment: {
            /** Record Id */
            record_id: string;
            /**
             * Started At
             * Format: date-time
             */
            started_at: string;
            /**
             * Ended At
             * Format: date-time
             */
            ended_at: string;
        };
        /** AttendanceRecordRead */
        AttendanceRecordRead: {
            /** Id */
            id: string;
            /** User Id */
            user_id: string;
            /** Employee Name */
            employee_name?: string | null;
            /**
             * Work Date
             * Format: date
             */
            work_date: string;
            /**
             * Kind
             * @enum {string}
             */
            kind: "regular" | "overtime";
            /**
             * Status
             * @enum {string}
             */
            status: "open" | "pending" | "approved" | "rejected";
            /**
             * Started At
             * Format: date-time
             */
            started_at: string;
            /** Ended At */
            ended_at?: string | null;
            /** Hours */
            hours?: number | null;
            /** Elapsed Hours */
            elapsed_hours?: number | null;
            /** Timezone */
            timezone: string;
            /** Missed Punch */
            missed_punch: boolean;
            /** Reviewed By */
            reviewed_by?: string | null;
            /** Reviewed At */
            reviewed_at?: string | null;
            /** Review Note */
            review_note?: string | null;
        };
        /** AttendanceRecordWithCorrection */
        AttendanceRecordWithCorrection: {
            /** Id */
            id: string;
            /** User Id */
            user_id: string;
            /** Employee Name */
            employee_name?: string | null;
            /**
             * Work Date
             * Format: date
             */
            work_date: string;
            /**
             * Kind
             * @enum {string}
             */
            kind: "regular" | "overtime";
            /**
             * Status
             * @enum {string}
             */
            status: "open" | "pending" | "approved" | "rejected";
            /**
             * Started At
             * Format: date-time
             */
            started_at: string;
            /** Ended At */
            ended_at?: string | null;
            /** Hours */
            hours?: number | null;
            /** Elapsed Hours */
            elapsed_hours?: number | null;
            /** Timezone */
            timezone: string;
            /** Missed Punch */
            missed_punch: boolean;
            /** Reviewed By */
            reviewed_by?: string | null;
            /** Reviewed At */
            reviewed_at?: string | null;
            /** Review Note */
            review_note?: string | null;
            pending_correction?: components["schemas"]["AttendanceCorrectionRead"] | null;
        };
        /** AttendanceReviewWrite */
        AttendanceReviewWrite: {
            /**
             * Decision
             * @enum {string}
             */
            decision: "approved" | "rejected";
            /** Note */
            note?: string | null;
        };
        /** AttendanceTodayRead */
        AttendanceTodayRead: {
            /**
             * Work Date
             * Format: date
             */
            work_date: string;
            /** Timezone */
            timezone: string;
            /** Records */
            records: components["schemas"]["AttendanceRecordRead"][];
        };
        /** AuditLogRead */
        AuditLogRead: {
            /** Id */
            id: string;
            /** Reference Entity */
            reference_entity?: string | null;
            /** Reference Id */
            reference_id?: string | null;
            /** Action */
            action?: string | null;
            /** Old Values */
            old_values?: unknown | null;
            /** New Values */
            new_values?: unknown | null;
            /** Actor Id */
            actor_id?: string | null;
            /** Ip Address */
            ip_address?: string | null;
            /** Timestamp */
            timestamp?: string | null;
            /** Created By */
            created_by?: string | null;
            /** Created At */
            created_at?: string | null;
            /** Updated At */
            updated_at?: string | null;
        };
        /** Body_boot_info_api_auth_boot_post */
        Body_boot_info_api_auth_boot_post: {
            /** Grant Type */
            grant_type?: string | null;
            /** Username */
            username: string;
            /** Password */
            password: string;
            /**
             * Scope
             * @default
             */
            scope: string;
            /** Client Id */
            client_id?: string | null;
            /** Client Secret */
            client_secret?: string | null;
        };
        /** Body_execute_import_api_import_export__entity__execute_post */
        Body_execute_import_api_import_export__entity__execute_post: {
            /**
             * File
             * Format: binary
             */
            file: string;
        };
        /** Body_execute_import_sheets_api_import_export__entity__execute_sheets_post */
        Body_execute_import_sheets_api_import_export__entity__execute_sheets_post: {
            /** Sheets Url */
            sheets_url: string;
        };
        /** Body_login_api_auth_login_post */
        Body_login_api_auth_login_post: {
            /** Grant Type */
            grant_type?: string | null;
            /** Username */
            username: string;
            /** Password */
            password: string;
            /**
             * Scope
             * @default
             */
            scope: string;
            /** Client Id */
            client_id?: string | null;
            /** Client Secret */
            client_secret?: string | null;
        };
        /** Body_send_custom_email_api_email_send_custom_post */
        Body_send_custom_email_api_email_send_custom_post: {
            /** Recipients */
            recipients: string[];
            /** Subject */
            subject: string;
            /** Html Body */
            html_body: string;
            /** Plain Body */
            plain_body?: string | null;
        };
        /** Body_send_record_notification_api_email_notify_post */
        Body_send_record_notification_api_email_notify_post: {
            /** Entity Name */
            entity_name: string;
            /** Record Id */
            record_id: string;
            /** Recipients */
            recipients?: string[] | null;
            /**
             * Event Type
             * @default created
             */
            event_type: string;
            /** Custom Message */
            custom_message?: string | null;
            /** Action Url */
            action_url?: string | null;
        };
        /** Body_send_test_email_api_email_send_test_post */
        Body_send_test_email_api_email_send_test_post: {
            /** Recipient */
            recipient: string;
        };
        /** Body_system_upload_attachment_api_attachments__entity___record_id__post */
        Body_system_upload_attachment_api_attachments__entity___record_id__post: {
            /**
             * File
             * Format: binary
             */
            file: string;
            /** Description */
            description?: string | null;
        };
        /** Body_track_activity_api_features_user_activity_track_post */
        Body_track_activity_api_features_user_activity_track_post: {
            /** Activity Type */
            activity_type: string;
            /** Entity Name */
            entity_name?: string | null;
            /** Page Path */
            page_path?: string | null;
            /** Page Label */
            page_label?: string | null;
        };
        /** Body_upload_attachment_api_entity__entity___record_id__attachments_post */
        Body_upload_attachment_api_entity__entity___record_id__attachments_post: {
            /**
             * File
             * Format: binary
             */
            file: string;
            /** Description */
            description?: string | null;
        };
        /** Body_upload_branding_logo_api_settings_branding_logo_post */
        Body_upload_branding_logo_api_settings_branding_logo_post: {
            /**
             * File
             * Format: binary
             */
            file: string;
        };
        /** Body_validate_import_api_import_export__entity__validate_post */
        Body_validate_import_api_import_export__entity__validate_post: {
            /**
             * File
             * Format: binary
             */
            file: string;
        };
        /** Body_validate_import_sheets_api_import_export__entity__validate_sheets_post */
        Body_validate_import_sheets_api_import_export__entity__validate_sheets_post: {
            /** Sheets Url */
            sheets_url: string;
        };
        /** BrandingSettingsUpdate */
        BrandingSettingsUpdate: {
            /** Organization Name */
            organization_name: string;
            /** Description */
            description?: string | null;
        };
        /**
         * BulkChildRequest
         * @description Request body for bulk child save.
         */
        BulkChildRequest: {
            /** Rows */
            rows: Record<string, never>[];
            /** Deleted Ids */
            deleted_ids?: string[] | null;
        };
        /** BulkDeleteRequest */
        BulkDeleteRequest: {
            /** Ids */
            ids: string[];
        };
        /** CarryOverIn */
        CarryOverIn: {
            /** Task Id */
            task_id: string;
            /** Reason */
            reason: string;
        };
        /** CollectionActionRequest */
        CollectionActionRequest: {
            /** Payload */
            payload?: Record<string, never> | null;
        };
        /** CommentCreate */
        CommentCreate: {
            /** Body */
            body: string;
            /** Parent Id */
            parent_id?: string | null;
        };
        /** CommentUpdate */
        CommentUpdate: {
            /** Body */
            body: string;
        };
        /** CreateEntityRequest */
        CreateEntityRequest: {
            /** Data */
            data: Record<string, never>;
            /** Children */
            children?: {
                [key: string]: Record<string, never>;
            } | null;
        };
        /** CreatePayrollPeriodRequest */
        CreatePayrollPeriodRequest: {
            /** Label */
            label?: string | null;
            /**
             * Period Type
             * @default bi_monthly
             */
            period_type: string;
            /**
             * Start Date
             * Format: date
             */
            start_date: string;
            /**
             * End Date
             * Format: date
             */
            end_date: string;
            /** Cutoff */
            cutoff?: string | null;
        };
        /** CustomExportRequest */
        CustomExportRequest: {
            /** Record Ids */
            record_ids?: string[] | null;
            /** Fields */
            fields?: string[] | null;
            /**
             * Format
             * @default xlsx
             */
            format: string;
        };
        /**
         * DashboardPreferencesUpdate
         * @description Request model for updating dashboard preferences.
         */
        DashboardPreferencesUpdate: {
            /** Field Config */
            field_config?: Record<string, never> | null;
            /** Dashboard Selections */
            dashboard_selections?: Record<string, never> | null;
        };
        /** DataEnvelope[AttendanceCorrectionRead] */
        DataEnvelope_AttendanceCorrectionRead_: {
            /**
             * Status
             * @enum {string}
             */
            status: "success" | "error";
            data?: components["schemas"]["AttendanceCorrectionRead"] | null;
        };
        /** DataEnvelope[AttendancePeriodApprovalResult] */
        DataEnvelope_AttendancePeriodApprovalResult_: {
            /**
             * Status
             * @enum {string}
             */
            status: "success" | "error";
            data?: components["schemas"]["AttendancePeriodApprovalResult"] | null;
        };
        /** DataEnvelope[AttendanceRecordRead] */
        DataEnvelope_AttendanceRecordRead_: {
            /**
             * Status
             * @enum {string}
             */
            status: "success" | "error";
            data?: components["schemas"]["AttendanceRecordRead"] | null;
        };
        /** DataEnvelope[AttendanceTodayRead] */
        DataEnvelope_AttendanceTodayRead_: {
            /**
             * Status
             * @enum {string}
             */
            status: "success" | "error";
            data?: components["schemas"]["AttendanceTodayRead"] | null;
        };
        /** DataEnvelope[List[WorkspaceListItem]] */
        DataEnvelope_List_WorkspaceListItem__: {
            /**
             * Status
             * @enum {string}
             */
            status: "success" | "error";
            /** Data */
            data?: components["schemas"]["WorkspaceListItem"][] | null;
        };
        /** DataEnvelope[List[WorkspaceMembershipRead]] */
        DataEnvelope_List_WorkspaceMembershipRead__: {
            /**
             * Status
             * @enum {string}
             */
            status: "success" | "error";
            /** Data */
            data?: components["schemas"]["WorkspaceMembershipRead"][] | null;
        };
        /** DataEnvelope[List[WorkspaceTeamRead]] */
        DataEnvelope_List_WorkspaceTeamRead__: {
            /**
             * Status
             * @enum {string}
             */
            status: "success" | "error";
            /** Data */
            data?: components["schemas"]["WorkspaceTeamRead"][] | null;
        };
        /** DataEnvelope[PayrollPeriodRead] */
        DataEnvelope_PayrollPeriodRead_: {
            /**
             * Status
             * @enum {string}
             */
            status: "success" | "error";
            data?: components["schemas"]["PayrollPeriodRead"] | null;
        };
        /** DataEnvelope[PayrollSettingsRead] */
        DataEnvelope_PayrollSettingsRead_: {
            /**
             * Status
             * @enum {string}
             */
            status: "success" | "error";
            data?: components["schemas"]["PayrollSettingsRead"] | null;
        };
        /** DataEnvelope[WorkspaceContextRead] */
        DataEnvelope_WorkspaceContextRead_: {
            /**
             * Status
             * @enum {string}
             */
            status: "success" | "error";
            data?: components["schemas"]["WorkspaceContextRead"] | null;
        };
        /** DataEnvelope[WorkspaceMembershipRead] */
        DataEnvelope_WorkspaceMembershipRead_: {
            /**
             * Status
             * @enum {string}
             */
            status: "success" | "error";
            data?: components["schemas"]["WorkspaceMembershipRead"] | null;
        };
        /** DataEnvelope[WorkspaceRead] */
        DataEnvelope_WorkspaceRead_: {
            /**
             * Status
             * @enum {string}
             */
            status: "success" | "error";
            data?: components["schemas"]["WorkspaceRead"] | null;
        };
        /** DataEnvelope[WorkspaceTeamRead] */
        DataEnvelope_WorkspaceTeamRead_: {
            /**
             * Status
             * @enum {string}
             */
            status: "success" | "error";
            data?: components["schemas"]["WorkspaceTeamRead"] | null;
        };
        /** DataEnvelope[list[AttendanceCorrectionRead]] */
        DataEnvelope_list_AttendanceCorrectionRead__: {
            /**
             * Status
             * @enum {string}
             */
            status: "success" | "error";
            /** Data */
            data?: components["schemas"]["AttendanceCorrectionRead"][] | null;
        };
        /** DataEnvelope[list[AttendanceRecordWithCorrection]] */
        DataEnvelope_list_AttendanceRecordWithCorrection__: {
            /**
             * Status
             * @enum {string}
             */
            status: "success" | "error";
            /** Data */
            data?: components["schemas"]["AttendanceRecordWithCorrection"][] | null;
        };
        /** DataOnly[DtrAdjustmentRead] */
        DataOnly_DtrAdjustmentRead_: {
            data: components["schemas"]["DtrAdjustmentRead"];
        };
        /** DataOnly[DtrBody] */
        DataOnly_DtrBody_: {
            data: components["schemas"]["DtrBody"];
        };
        /** DataOnly[FinalBody] */
        DataOnly_FinalBody_: {
            data: components["schemas"]["FinalBody"];
        };
        /** DataOnly[PayProfile] */
        DataOnly_PayProfile_: {
            data: components["schemas"]["PayProfile"];
        };
        /** DataOnly[PayrollPeriodRead] */
        DataOnly_PayrollPeriodRead_: {
            data: components["schemas"]["PayrollPeriodRead"];
        };
        /** DataOnly[PayrollRunDetail] */
        DataOnly_PayrollRunDetail_: {
            data: components["schemas"]["PayrollRunDetail"];
        };
        /** DataOnly[PayrollRunLineRead] */
        DataOnly_PayrollRunLineRead_: {
            data: components["schemas"]["PayrollRunLineRead"];
        };
        /** DataOnly[PayrollRunLockBody] */
        DataOnly_PayrollRunLockBody_: {
            data: components["schemas"]["PayrollRunLockBody"];
        };
        /** DataOnly[PayslipRead] */
        DataOnly_PayslipRead_: {
            data: components["schemas"]["PayslipRead"];
        };
        /** DataOnly[list[PayrollRunSummary]] */
        DataOnly_list_PayrollRunSummary__: {
            /** Data */
            data: components["schemas"]["PayrollRunSummary"][];
        };
        /** DataOnly[list[RunTaskRow]] */
        DataOnly_list_RunTaskRow__: {
            /** Data */
            data: components["schemas"]["RunTaskRow"][];
        };
        /** DataResponse[DepartmentListItem] */
        DataResponse_DepartmentListItem_: {
            /**
             * Status
             * @default success
             */
            status: string;
            /** Message */
            message?: string | null;
            data: components["schemas"]["DepartmentListItem"];
        };
        /** DataResponse[ItemGroupRead] */
        DataResponse_ItemGroupRead_: {
            /**
             * Status
             * @default success
             */
            status: string;
            /** Message */
            message?: string | null;
            data: components["schemas"]["ItemGroupRead"];
        };
        /** DataResponse[ItemRead] */
        DataResponse_ItemRead_: {
            /**
             * Status
             * @default success
             */
            status: string;
            /** Message */
            message?: string | null;
            data: components["schemas"]["ItemRead"];
        };
        /** DataResponse[ItemsPage[AuditLogRead]] */
        DataResponse_ItemsPage_AuditLogRead__: {
            /**
             * Status
             * @default success
             */
            status: string;
            /** Message */
            message?: string | null;
            data: components["schemas"]["ItemsPage_AuditLogRead_"];
        };
        /** DataResponse[ItemsPage[LedgerRead]] */
        DataResponse_ItemsPage_LedgerRead__: {
            /**
             * Status
             * @default success
             */
            status: string;
            /** Message */
            message?: string | null;
            data: components["schemas"]["ItemsPage_LedgerRead_"];
        };
        /** DataResponse[ProjectMemberListItem] */
        DataResponse_ProjectMemberListItem_: {
            /**
             * Status
             * @default success
             */
            status: string;
            /** Message */
            message?: string | null;
            data: components["schemas"]["ProjectMemberListItem"];
        };
        /** DataResponse[ProjectRead] */
        DataResponse_ProjectRead_: {
            /**
             * Status
             * @default success
             */
            status: string;
            /** Message */
            message?: string | null;
            data: components["schemas"]["ProjectRead"];
        };
        /** DataResponse[PurchaseReceiptRead] */
        DataResponse_PurchaseReceiptRead_: {
            /**
             * Status
             * @default success
             */
            status: string;
            /** Message */
            message?: string | null;
            data: components["schemas"]["PurchaseReceiptRead"];
        };
        /** DataResponse[PurchaseRequestRead] */
        DataResponse_PurchaseRequestRead_: {
            /**
             * Status
             * @default success
             */
            status: string;
            /** Message */
            message?: string | null;
            data: components["schemas"]["PurchaseRequestRead"];
        };
        /** DataResponse[TaskApprovalRead] */
        DataResponse_TaskApprovalRead_: {
            /**
             * Status
             * @default success
             */
            status: string;
            /** Message */
            message?: string | null;
            data: components["schemas"]["TaskApprovalRead"];
        };
        /** DataResponse[TaskAssignmentRead] */
        DataResponse_TaskAssignmentRead_: {
            /**
             * Status
             * @default success
             */
            status: string;
            /** Message */
            message?: string | null;
            data: components["schemas"]["TaskAssignmentRead"];
        };
        /** DataResponse[TaskCategoryListItem] */
        DataResponse_TaskCategoryListItem_: {
            /**
             * Status
             * @default success
             */
            status: string;
            /** Message */
            message?: string | null;
            data: components["schemas"]["TaskCategoryListItem"];
        };
        /** DataResponse[TaskRead] */
        DataResponse_TaskRead_: {
            /**
             * Status
             * @default success
             */
            status: string;
            /** Message */
            message?: string | null;
            data: components["schemas"]["TaskRead"];
        };
        /** DataResponse[TaskSubmissionRead] */
        DataResponse_TaskSubmissionRead_: {
            /**
             * Status
             * @default success
             */
            status: string;
            /** Message */
            message?: string | null;
            data: components["schemas"]["TaskSubmissionRead"];
        };
        /** DataResponse[TaskSummaryRead] */
        DataResponse_TaskSummaryRead_: {
            /**
             * Status
             * @default success
             */
            status: string;
            /** Message */
            message?: string | null;
            data: components["schemas"]["TaskSummaryRead"];
        };
        /** DataResponse[TaskTypeListItem] */
        DataResponse_TaskTypeListItem_: {
            /**
             * Status
             * @default success
             */
            status: string;
            /** Message */
            message?: string | null;
            data: components["schemas"]["TaskTypeListItem"];
        };
        /** DataResponse[list[ItemGroupRead]] */
        DataResponse_list_ItemGroupRead__: {
            /**
             * Status
             * @default success
             */
            status: string;
            /** Message */
            message?: string | null;
            /** Data */
            data: components["schemas"]["ItemGroupRead"][];
        };
        /** DataResponse[list[ItemRead]] */
        DataResponse_list_ItemRead__: {
            /**
             * Status
             * @default success
             */
            status: string;
            /** Message */
            message?: string | null;
            /** Data */
            data: components["schemas"]["ItemRead"][];
        };
        /** DataResponse[list[PurchaseReceiptRead]] */
        DataResponse_list_PurchaseReceiptRead__: {
            /**
             * Status
             * @default success
             */
            status: string;
            /** Message */
            message?: string | null;
            /** Data */
            data: components["schemas"]["PurchaseReceiptRead"][];
        };
        /** DataResponse[list[PurchaseRequestRead]] */
        DataResponse_list_PurchaseRequestRead__: {
            /**
             * Status
             * @default success
             */
            status: string;
            /** Message */
            message?: string | null;
            /** Data */
            data: components["schemas"]["PurchaseRequestRead"][];
        };
        /** DataResponse[list[TaskSubmissionListItem]] */
        DataResponse_list_TaskSubmissionListItem__: {
            /**
             * Status
             * @default success
             */
            status: string;
            /** Message */
            message?: string | null;
            /** Data */
            data: components["schemas"]["TaskSubmissionListItem"][];
        };
        /** DepartmentCreate */
        DepartmentCreate: {
            /** Name */
            name: string;
            /** Head User Id */
            head_user_id?: string | null;
        };
        /**
         * DepartmentListItem
         * @description Row shape for department lists. Same fields as DepartmentRead.
         */
        DepartmentListItem: {
            /** Id */
            id: string;
            /** Name */
            name?: string | null;
            /** Head User Id */
            head_user_id?: string | null;
        };
        /** DepartmentUpdate */
        DepartmentUpdate: {
            /** Name */
            name?: string | null;
            /** Head User Id */
            head_user_id?: string | null;
        };
        /** DirectoryUserRead */
        DirectoryUserRead: {
            /** Id */
            id: string;
            /** Username */
            username: string;
            /** Email */
            email: string;
            /** Full Name */
            full_name: string;
            /** Is Active */
            is_active: boolean;
        };
        /** DocumentActionRequest */
        DocumentActionRequest: {
            /** Payload */
            payload?: Record<string, never> | null;
        };
        /** DtrAdjustmentEntry */
        DtrAdjustmentEntry: {
            /** Id */
            id?: string | null;
            /** Adjustment Type */
            adjustment_type?: string | null;
            /** Minutes */
            minutes?: number | null;
            /** Reason */
            reason?: string | null;
        };
        /** DtrAdjustmentRead */
        DtrAdjustmentRead: {
            /** Id */
            id: string;
            /** Created By */
            created_by?: string | null;
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
            /** Last Modified By */
            last_modified_by?: string | null;
            /**
             * Updated At
             * Format: date-time
             */
            updated_at: string;
            /** Payroll Period Id */
            payroll_period_id: string;
            /** Employee Id */
            employee_id: string;
            /**
             * Work Date
             * Format: date
             */
            work_date: string;
            /** Adjustment Type */
            adjustment_type: string;
            /** Minutes */
            minutes?: number | null;
            /** Punch In Override */
            punch_in_override?: string | null;
            /** Punch Out Override */
            punch_out_override?: string | null;
            /** Reason */
            reason: string;
        };
        /** DtrApprovalIn */
        DtrApprovalIn: {
            /**
             * Acknowledge Anomalies
             * @default false
             */
            acknowledge_anomalies: boolean;
            /** Acknowledgement Reason */
            acknowledgement_reason?: string | null;
        };
        /** DtrBody */
        DtrBody: {
            /** Dtr Status */
            dtr_status: string;
            /** Rows */
            rows: components["schemas"]["DtrDay"][];
            /** Anomalies */
            anomalies: components["schemas"]["AnomalyRow"][];
        };
        /** DtrDay */
        DtrDay: {
            /** Work Date */
            work_date: string;
            /** Punch In */
            punch_in?: string | null;
            /** Punch Out */
            punch_out?: string | null;
            /** Worked Minutes */
            worked_minutes: number;
            /** Late Minutes */
            late_minutes: number;
            /** Undertime Minutes */
            undertime_minutes: number;
            /** Potential Overtime Minutes */
            potential_overtime_minutes: number;
            /** Absent */
            absent: boolean;
            /** Anomalies */
            anomalies: string[];
            /** Adjustments */
            adjustments: components["schemas"]["DtrAdjustmentEntry"][];
        };
        /** EmployeeProfileIn */
        EmployeeProfileIn: {
            /** Is Monthly */
            is_monthly: boolean;
            /** Is Task Based */
            is_task_based: boolean;
            /** Base Rate */
            base_rate?: number | string | null;
            /**
             * Rate Divisor
             * @default 313
             */
            rate_divisor: number;
            /**
             * Hours Per Day
             * @default 8
             */
            hours_per_day: number | string;
        };
        /** EmployeeRateRequest */
        EmployeeRateRequest: {
            /** Task Type Id */
            task_type_id: string;
            /** User Id */
            user_id: string;
            /** Rate */
            rate: number | string;
            /**
             * Is Assigned
             * @default true
             */
            is_assigned: boolean;
        };
        /** FavoriteCreate */
        FavoriteCreate: {
            /** Entity Name */
            entity_name: string;
            /** Record Id */
            record_id: string;
            /** Label */
            label?: string | null;
        };
        /** FinalBody */
        FinalBody: {
            /** Run Status */
            run_status: string;
            /** Period Status */
            period_status: string;
            /** Lines */
            lines: components["schemas"]["FinalLineRead"][];
            /** Gross Pay */
            gross_pay: string;
            /** Total Deductions */
            total_deductions: string;
            /** Net Pay */
            net_pay: string;
            payslip?: components["schemas"]["PayslipRead"] | null;
        };
        /**
         * FinalLineRead
         * @description A payslip line or, before approval, a draft run line. The route excludes unset keys.
         */
        FinalLineRead: {
            /** Id */
            id: string;
            /** Created By */
            created_by?: string | null;
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
            /** Last Modified By */
            last_modified_by?: string | null;
            /**
             * Updated At
             * Format: date-time
             */
            updated_at: string;
            /** Payslip Id */
            payslip_id?: string | null;
            /** Payroll Run Id */
            payroll_run_id?: string | null;
            /** Line Type */
            line_type: string;
            /** Source */
            source: string;
            /** Description */
            description: string;
            /** Amount */
            amount: number;
            /** Reference Type */
            reference_type?: string | null;
            /** Reference Id */
            reference_id?: string | null;
            /** Override Reason */
            override_reason?: string | null;
        };
        /** GeneratePayrollRequest */
        GeneratePayrollRequest: {
            /** Payroll Period Id */
            payroll_period_id: string;
        };
        /** HTTPValidationError */
        HTTPValidationError: {
            /** Detail */
            detail?: components["schemas"]["ValidationError"][];
        };
        /** ItemGroupRead */
        ItemGroupRead: {
            /** Id */
            id: string;
            /** Name */
            name?: string | null;
            /** Description */
            description?: string | null;
        };
        /** ItemGroupWrite */
        ItemGroupWrite: {
            /** Name */
            name?: string | null;
            /** Description */
            description?: string | null;
        };
        /** ItemRead */
        ItemRead: {
            /** Id */
            id: string;
            /** Code */
            code?: string | null;
            /** Name */
            name?: string | null;
            /** Group Id */
            group_id?: string | null;
            /** Group Name */
            group_name?: string | null;
            /** Unit */
            unit?: string | null;
            /** On Hand */
            on_hand: number;
            /** Reorder Level */
            reorder_level?: number | null;
            /** Reorder Alert */
            reorder_alert: boolean;
            /** Is Active */
            is_active?: boolean | null;
            /** Opening Balance Recorded */
            opening_balance_recorded?: boolean | null;
        };
        /** ItemWrite */
        ItemWrite: {
            /** Code */
            code?: string | null;
            /** Name */
            name?: string | null;
            /** Group Id */
            group_id?: string | null;
            /** Unit */
            unit?: string | null;
            /** Reorder Level */
            reorder_level?: number | null;
            /** Is Active */
            is_active?: boolean | null;
        };
        /** ItemsPage[AuditLogRead] */
        ItemsPage_AuditLogRead_: {
            /** Total */
            total: number;
            /** Page */
            page: number;
            /** Page Size */
            page_size: number;
            /** Items */
            items: components["schemas"]["AuditLogRead"][];
        };
        /** ItemsPage[LedgerRead] */
        ItemsPage_LedgerRead_: {
            /** Total */
            total: number;
            /** Page */
            page: number;
            /** Page Size */
            page_size: number;
            /** Items */
            items: components["schemas"]["LedgerRead"][];
        };
        /** LedgerRead */
        LedgerRead: {
            /** Id */
            id: string;
            /** Reference Entity */
            reference_entity?: string | null;
            /** Reference Id */
            reference_id?: string | null;
            /** User Id */
            user_id?: string | null;
            /** Amount */
            amount?: number | null;
            /** Entry Type */
            entry_type?: string | null;
            /** Description */
            description?: string | null;
            /** Period */
            period?: string | null;
            /** Created At */
            created_at?: string | null;
            /** Updated At */
            updated_at?: string | null;
        };
        /** ListPage[AttendanceEmployeeGroupRead] */
        ListPage_AttendanceEmployeeGroupRead_: {
            /**
             * Status
             * @default success
             */
            status: string;
            /** Data */
            data: components["schemas"]["AttendanceEmployeeGroupRead"][];
            /** Total */
            total: number;
            /** Page */
            page: number;
            /** Page Size */
            page_size: number;
        };
        /** ListPage[AttendanceRecordRead] */
        ListPage_AttendanceRecordRead_: {
            /**
             * Status
             * @default success
             */
            status: string;
            /** Data */
            data: components["schemas"]["AttendanceRecordRead"][];
            /** Total */
            total: number;
            /** Page */
            page: number;
            /** Page Size */
            page_size: number;
        };
        /** ListPage[DepartmentListItem] */
        ListPage_DepartmentListItem_: {
            /**
             * Status
             * @default success
             */
            status: string;
            /** Data */
            data: components["schemas"]["DepartmentListItem"][];
            /** Total */
            total: number;
            /** Page */
            page: number;
            /** Page Size */
            page_size: number;
        };
        /** ListPage[PayProfileListItem] */
        ListPage_PayProfileListItem_: {
            /**
             * Status
             * @default success
             */
            status: string;
            /** Data */
            data: components["schemas"]["PayProfileListItem"][];
            /** Total */
            total: number;
            /** Page */
            page: number;
            /** Page Size */
            page_size: number;
        };
        /** ListPage[PayslipListItem] */
        ListPage_PayslipListItem_: {
            /**
             * Status
             * @default success
             */
            status: string;
            /** Data */
            data: components["schemas"]["PayslipListItem"][];
            /** Total */
            total: number;
            /** Page */
            page: number;
            /** Page Size */
            page_size: number;
        };
        /** ListPage[ProjectListItem] */
        ListPage_ProjectListItem_: {
            /**
             * Status
             * @default success
             */
            status: string;
            /** Data */
            data: components["schemas"]["ProjectListItem"][];
            /** Total */
            total: number;
            /** Page */
            page: number;
            /** Page Size */
            page_size: number;
        };
        /** ListPage[ProjectMemberListItem] */
        ListPage_ProjectMemberListItem_: {
            /**
             * Status
             * @default success
             */
            status: string;
            /** Data */
            data: components["schemas"]["ProjectMemberListItem"][];
            /** Total */
            total: number;
            /** Page */
            page: number;
            /** Page Size */
            page_size: number;
        };
        /** ListPage[TaskAssignmentRead] */
        ListPage_TaskAssignmentRead_: {
            /**
             * Status
             * @default success
             */
            status: string;
            /** Data */
            data: components["schemas"]["TaskAssignmentRead"][];
            /** Total */
            total: number;
            /** Page */
            page: number;
            /** Page Size */
            page_size: number;
        };
        /** ListPage[TaskCategoryListItem] */
        ListPage_TaskCategoryListItem_: {
            /**
             * Status
             * @default success
             */
            status: string;
            /** Data */
            data: components["schemas"]["TaskCategoryListItem"][];
            /** Total */
            total: number;
            /** Page */
            page: number;
            /** Page Size */
            page_size: number;
        };
        /** ListPage[TaskLinkListItem] */
        ListPage_TaskLinkListItem_: {
            /**
             * Status
             * @default success
             */
            status: string;
            /** Data */
            data: components["schemas"]["TaskLinkListItem"][];
            /** Total */
            total: number;
            /** Page */
            page: number;
            /** Page Size */
            page_size: number;
        };
        /** ListPage[TaskTypeListItem] */
        ListPage_TaskTypeListItem_: {
            /**
             * Status
             * @default success
             */
            status: string;
            /** Data */
            data: components["schemas"]["TaskTypeListItem"][];
            /** Total */
            total: number;
            /** Page */
            page: number;
            /** Page Size */
            page_size: number;
        };
        /** MembershipRequest */
        MembershipRequest: {
            /** User Id */
            user_id: string;
            /**
             * Membership Role
             * @default supervisor
             */
            membership_role: string;
            /**
             * Is Home
             * @default false
             */
            is_home: boolean;
        };
        /** OccurrenceUpdate */
        OccurrenceUpdate: {
            /** Status */
            status?: ("scheduled" | "cancelled") | null;
            /** Title Override */
            title_override?: string | null;
        };
        /** OpeningBalanceWrite */
        OpeningBalanceWrite: {
            /** Quantity */
            quantity?: number | null;
            /** Reason */
            reason?: string | null;
        };
        /** OverrideIn */
        OverrideIn: {
            /**
             * Line Type
             * @enum {string}
             */
            line_type: "earning" | "deduction";
            /** Description */
            description: string;
            /** Amount */
            amount: number | string;
            /** Reason */
            reason: string;
        };
        /** OverrideUpdateIn */
        OverrideUpdateIn: {
            /** Description */
            description: string;
            /** Amount */
            amount: number | string;
            /** Reason */
            reason: string;
        };
        /** PagedEnvelope[DirectoryUserRead] */
        PagedEnvelope_DirectoryUserRead_: {
            /**
             * Status
             * @enum {string}
             */
            status: "success" | "error";
            /**
             * Data
             * @default []
             */
            data: components["schemas"]["DirectoryUserRead"][];
            /** Total */
            total?: number | null;
            /** Page */
            page?: number | null;
            /** Page Size */
            page_size?: number | null;
        };
        /** PagedEnvelope[PayrollPeriodRead] */
        PagedEnvelope_PayrollPeriodRead_: {
            /**
             * Status
             * @enum {string}
             */
            status: "success" | "error";
            /**
             * Data
             * @default []
             */
            data: components["schemas"]["PayrollPeriodRead"][];
            /** Total */
            total?: number | null;
            /** Page */
            page?: number | null;
            /** Page Size */
            page_size?: number | null;
        };
        /** PasswordUpdate */
        PasswordUpdate: {
            /** Current Password */
            current_password: string;
            /** New Password */
            new_password: string;
            /** Confirm Password */
            confirm_password: string;
        };
        /** PayProfile */
        PayProfile: {
            /** Id */
            id: string;
            /** Username */
            username: string;
            /** Email */
            email: string;
            /** Full Name */
            full_name: string;
            /** Is Monthly */
            is_monthly: boolean;
            /** Is Task Based */
            is_task_based: boolean;
            /** Base Rate */
            base_rate?: string | null;
            /** Rate Divisor */
            rate_divisor: number;
            /** Hours Per Day */
            hours_per_day: string;
        };
        /** PayProfileListItem */
        PayProfileListItem: {
            /** Id */
            id: string;
            /** Username */
            username: string;
            /** Email */
            email: string;
            /** Full Name */
            full_name: string;
            /** Is Monthly */
            is_monthly: boolean;
            /** Is Task Based */
            is_task_based: boolean;
            /** Base Rate */
            base_rate?: string | null;
            /** Rate Divisor */
            rate_divisor: number;
            /** Hours Per Day */
            hours_per_day: string;
            /** Task Rate Count */
            task_rate_count: number;
        };
        /** PayrollGenerateActionResponse */
        PayrollGenerateActionResponse: {
            /** Status */
            status: string;
            /** Message */
            message: string;
            data: components["schemas"]["PayrollRunLockBody"];
            /** Errors */
            errors?: {
                [key: string]: string;
            } | null;
        };
        /** PayrollPeriodActionResponse */
        PayrollPeriodActionResponse: {
            /** Status */
            status: string;
            /** Message */
            message: string;
            data: components["schemas"]["PayrollPeriodRead"];
            /** Errors */
            errors?: {
                [key: string]: string;
            } | null;
        };
        /** PayrollPeriodRead */
        PayrollPeriodRead: {
            /** Id */
            id: string;
            /** Created By */
            created_by?: string | null;
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
            /** Last Modified By */
            last_modified_by?: string | null;
            /**
             * Updated At
             * Format: date-time
             */
            updated_at: string;
            /** Label */
            label?: string | null;
            /** Period Type */
            period_type?: string | null;
            /** Start Date */
            start_date?: string | null;
            /** End Date */
            end_date?: string | null;
            /** Cutoff */
            cutoff?: string | null;
            /** Status */
            status: string;
            /** Is Auto Generated */
            is_auto_generated?: boolean | null;
            /** Pay Date */
            pay_date?: string | null;
            /** Locked At */
            locked_at?: string | null;
            /** Locked By */
            locked_by?: string | null;
            /** Approved At */
            approved_at?: string | null;
            /** Approved By */
            approved_by?: string | null;
            /** Paid At */
            paid_at?: string | null;
            /** Paid By */
            paid_by?: string | null;
        };
        /** PayrollRateChange */
        PayrollRateChange: {
            /** Line Item Id */
            line_item_id: string;
            /** Rate */
            rate: number | string;
        };
        /** PayrollRunDetail */
        PayrollRunDetail: {
            run: components["schemas"]["PayrollRunRead"];
            period: components["schemas"]["PayrollPeriodRead"];
            /** Timezone */
            timezone: string;
            employee: components["schemas"]["RunEmployee"];
            summary: components["schemas"]["RunSummary"];
        };
        /** PayrollRunLineRead */
        PayrollRunLineRead: {
            /** Id */
            id: string;
            /** Created By */
            created_by?: string | null;
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
            /** Last Modified By */
            last_modified_by?: string | null;
            /**
             * Updated At
             * Format: date-time
             */
            updated_at: string;
            /** Payroll Run Id */
            payroll_run_id: string;
            /** Line Type */
            line_type: string;
            /** Source */
            source: string;
            /** Description */
            description: string;
            /** Amount */
            amount: number;
            /** Reference Type */
            reference_type?: string | null;
            /** Reference Id */
            reference_id?: string | null;
            /** Override Reason */
            override_reason?: string | null;
        };
        /** PayrollRunLockBody */
        PayrollRunLockBody: {
            /** Count */
            count: number;
            /** Runs */
            runs: components["schemas"]["PayrollRunRead"][];
        };
        /** PayrollRunRead */
        PayrollRunRead: {
            /** Id */
            id: string;
            /** Created By */
            created_by?: string | null;
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
            /** Last Modified By */
            last_modified_by?: string | null;
            /**
             * Updated At
             * Format: date-time
             */
            updated_at: string;
            /** Payroll Period Id */
            payroll_period_id: string;
            /** Employee Id */
            employee_id: string;
            /** Is Monthly */
            is_monthly: boolean;
            /** Is Task Based */
            is_task_based: boolean;
            /** Base Rate Snapshot */
            base_rate_snapshot?: number | null;
            /** Rate Divisor Snapshot */
            rate_divisor_snapshot: number;
            /** Hours Per Day Snapshot */
            hours_per_day_snapshot: number;
            /** Status */
            status: string;
            /** Dtr Status */
            dtr_status: string;
            /** Dtr Approved By */
            dtr_approved_by?: string | null;
            /** Dtr Approved At */
            dtr_approved_at?: string | null;
            /** Anomaly Acknowledged By */
            anomaly_acknowledged_by?: string | null;
            /** Anomaly Acknowledged At */
            anomaly_acknowledged_at?: string | null;
            /** Anomaly Acknowledgement Reason */
            anomaly_acknowledgement_reason?: string | null;
            /** Approved By */
            approved_by?: string | null;
            /** Approved At */
            approved_at?: string | null;
        };
        /** PayrollRunSummary */
        PayrollRunSummary: {
            /** Id */
            id: string;
            /** Created By */
            created_by?: string | null;
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
            /** Last Modified By */
            last_modified_by?: string | null;
            /**
             * Updated At
             * Format: date-time
             */
            updated_at: string;
            /** Payroll Period Id */
            payroll_period_id: string;
            /** Employee Id */
            employee_id: string;
            /** Is Monthly */
            is_monthly: boolean;
            /** Is Task Based */
            is_task_based: boolean;
            /** Base Rate Snapshot */
            base_rate_snapshot?: number | null;
            /** Rate Divisor Snapshot */
            rate_divisor_snapshot: number;
            /** Hours Per Day Snapshot */
            hours_per_day_snapshot: number;
            /** Status */
            status: string;
            /** Dtr Status */
            dtr_status: string;
            /** Dtr Approved By */
            dtr_approved_by?: string | null;
            /** Dtr Approved At */
            dtr_approved_at?: string | null;
            /** Anomaly Acknowledged By */
            anomaly_acknowledged_by?: string | null;
            /** Anomaly Acknowledged At */
            anomaly_acknowledged_at?: string | null;
            /** Anomaly Acknowledgement Reason */
            anomaly_acknowledgement_reason?: string | null;
            /** Approved By */
            approved_by?: string | null;
            /** Approved At */
            approved_at?: string | null;
            /** Employee Name */
            employee_name: string;
            /** Tasks Pending Count */
            tasks_pending_count: number;
            /** Draft Net */
            draft_net: string;
        };
        /** PayrollSettingsRead */
        PayrollSettingsRead: {
            /** Id */
            id: string;
            /** Currency */
            currency?: string | null;
            /** Cutoff Rule */
            cutoff_rule?: string | null;
            /** Default Period Start Day */
            default_period_start_day?: number | null;
            /** Default Period End Day */
            default_period_end_day?: number | null;
            /** Auto Approve Threshold */
            auto_approve_threshold?: string | null;
            /** Require Hr Approval */
            require_hr_approval?: boolean | null;
            /** Notify Users On Payment */
            notify_users_on_payment?: boolean | null;
            /** Shift Start */
            shift_start?: string | null;
            /** Shift End */
            shift_end?: string | null;
            /** Grace Minutes */
            grace_minutes?: number | null;
            /** Overtime Multiplier */
            overtime_multiplier?: string | null;
            /** Work Week */
            work_week?: string | null;
        };
        /** PayrollSettingsSaved */
        PayrollSettingsSaved: {
            /** Status */
            status: string;
            /** Message */
            message: string;
            data: components["schemas"]["PayrollSettingsRead"];
        };
        /**
         * PayrollSettingsUpdate
         * @description Editable payroll settings. Unknown fields are rejected.
         */
        PayrollSettingsUpdate: {
            /** Currency */
            currency?: string | null;
            /** Cutoff Rule */
            cutoff_rule?: string | null;
            /** Default Period Start Day */
            default_period_start_day?: number | null;
            /** Default Period End Day */
            default_period_end_day?: number | null;
            /** Auto Approve Threshold */
            auto_approve_threshold?: number | string | null;
            /** Require Hr Approval */
            require_hr_approval?: boolean | null;
            /** Notify Users On Payment */
            notify_users_on_payment?: boolean | null;
            /** Shift Start */
            shift_start?: string | null;
            /** Shift End */
            shift_end?: string | null;
            /** Grace Minutes */
            grace_minutes?: number | null;
            /** Overtime Multiplier */
            overtime_multiplier?: number | string | null;
            /** Work Week */
            work_week?: string | null;
        };
        /** PayslipLineRead */
        PayslipLineRead: {
            /** Id */
            id: string;
            /** Created By */
            created_by?: string | null;
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
            /** Last Modified By */
            last_modified_by?: string | null;
            /**
             * Updated At
             * Format: date-time
             */
            updated_at: string;
            /** Payslip Id */
            payslip_id: string;
            /** Line Type */
            line_type: string;
            /** Source */
            source: string;
            /** Description */
            description: string;
            /** Amount */
            amount: number;
            /** Reference Type */
            reference_type?: string | null;
            /** Reference Id */
            reference_id?: string | null;
        };
        /** PayslipListItem */
        PayslipListItem: {
            /** Id */
            id: string;
            /** Created By */
            created_by?: string | null;
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
            /** Last Modified By */
            last_modified_by?: string | null;
            /**
             * Updated At
             * Format: date-time
             */
            updated_at: string;
            /** Payroll Run Id */
            payroll_run_id: string;
            /** Employee Id */
            employee_id: string;
            /** Payroll Period Id */
            payroll_period_id: string;
            /** Snapshot */
            snapshot: Record<string, never>;
            /** Gross Pay */
            gross_pay: number;
            /** Total Deductions */
            total_deductions: number;
            /** Net Pay */
            net_pay: number;
            /** Period Label */
            period_label?: string | null;
            /** Period Start Date */
            period_start_date?: string | null;
            /** Period End Date */
            period_end_date?: string | null;
            /** Period Status */
            period_status: string;
            /**
             * Status
             * @enum {string}
             */
            status: "paid" | "approved";
            /** Line Items */
            line_items: components["schemas"]["PayslipLineRead"][];
        };
        /** PayslipRead */
        PayslipRead: {
            /** Id */
            id: string;
            /** Created By */
            created_by?: string | null;
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
            /** Last Modified By */
            last_modified_by?: string | null;
            /**
             * Updated At
             * Format: date-time
             */
            updated_at: string;
            /** Payroll Run Id */
            payroll_run_id: string;
            /** Employee Id */
            employee_id: string;
            /** Payroll Period Id */
            payroll_period_id: string;
            /** Snapshot */
            snapshot: Record<string, never>;
            /** Gross Pay */
            gross_pay: number;
            /** Total Deductions */
            total_deductions: number;
            /** Net Pay */
            net_pay: number;
        };
        /** PlannerEventCreate */
        PlannerEventCreate: {
            /** Title */
            title: string;
            /** Description */
            description?: string | null;
            /**
             * Event Type
             * @default event
             * @enum {string}
             */
            event_type: "plan" | "milestone" | "event" | "lesson" | "recording" | "holiday" | "non_working";
            /** Project Id */
            project_id?: string | null;
            /** Workspace Id */
            workspace_id?: string | null;
            /** Team Id */
            team_id?: string | null;
            /**
             * Starts At
             * Format: date-time
             */
            starts_at: string;
            /**
             * Ends At
             * Format: date-time
             */
            ends_at: string;
            /** Timezone */
            timezone?: string | null;
            /**
             * All Day
             * @default false
             */
            all_day: boolean;
            /**
             * Artist Portal Visible
             * @default false
             */
            artist_portal_visible: boolean;
            /** Resource Id */
            resource_id?: string | null;
        };
        /** PlannerEventUpdate */
        PlannerEventUpdate: {
            /** Title */
            title?: string | null;
            /** Description */
            description?: string | null;
            /** Event Type */
            event_type?: ("plan" | "milestone" | "event" | "lesson" | "recording" | "holiday" | "non_working") | null;
            /** Project Id */
            project_id?: string | null;
            /** Team Id */
            team_id?: string | null;
            /** Starts At */
            starts_at?: string | null;
            /** Ends At */
            ends_at?: string | null;
            /** Timezone */
            timezone?: string | null;
            /** All Day */
            all_day?: boolean | null;
            /** Artist Portal Visible */
            artist_portal_visible?: boolean | null;
            /** Status */
            status?: ("scheduled" | "cancelled" | "completed") | null;
        };
        /** ProfileUpdate */
        ProfileUpdate: {
            /** Full Name */
            full_name?: string | null;
            /** First Name */
            first_name?: string | null;
            /** Last Name */
            last_name?: string | null;
            /** Contact Number */
            contact_number?: string | null;
            /** Email */
            email?: string | null;
            /** Is Active */
            is_active?: boolean | null;
        };
        /** ProjectCreate */
        ProjectCreate: {
            /** Name */
            name: string;
            /** Description */
            description?: string | null;
            /**
             * Project Type
             * @default general
             * @enum {string}
             */
            project_type: "album_ep" | "event" | "general";
            /** Color */
            color?: string | null;
            /** Icon */
            icon?: string | null;
            /** Start Date */
            start_date?: string | null;
            /** End Date */
            end_date?: string | null;
            /**
             * Is Continuous
             * @default false
             */
            is_continuous: boolean;
            /** Manager Id */
            manager_id: string;
            /**
             * Status
             * @default active
             * @enum {string}
             */
            status: "active" | "archived" | "closed";
            /** Workspace Id */
            workspace_id?: string | null;
            /** Team Id */
            team_id?: string | null;
        };
        /**
         * ProjectListItem
         * @description Row shape for project lists. Same fields as ProjectRead.
         */
        ProjectListItem: {
            /** Id */
            id: string;
            /** Name */
            name?: string | null;
            /** Description */
            description?: string | null;
            /** Project Type */
            project_type?: string | null;
            /** Workspace Id */
            workspace_id?: string | null;
            /** Team Id */
            team_id?: string | null;
            /** Manager Id */
            manager_id?: string | null;
            /** Status */
            status?: string | null;
            /** Start Date */
            start_date?: string | null;
            /** End Date */
            end_date?: string | null;
            /** Is Continuous */
            is_continuous?: boolean | null;
            /** Color */
            color?: string | null;
            /** Icon */
            icon?: string | null;
        };
        /** ProjectMemberCreate */
        ProjectMemberCreate: {
            /** User Id */
            user_id: string;
            /**
             * Role
             * @default member
             * @enum {string}
             */
            role: "manager" | "member";
        };
        /**
         * ProjectMemberListItem
         * @description Row shape for member lists. Same fields as ProjectMemberRead.
         */
        ProjectMemberListItem: {
            /** Id */
            id: string;
            /** Project Id */
            project_id?: string | null;
            /** User Id */
            user_id?: string | null;
            /** Role */
            role?: string | null;
            /** Joined At */
            joined_at?: string | null;
            /** Is Active */
            is_active?: boolean | null;
        };
        /** ProjectMemberUpdate */
        ProjectMemberUpdate: {
            /** Role */
            role?: ("manager" | "member") | null;
            /** Is Active */
            is_active?: boolean | null;
        };
        /** ProjectRead */
        ProjectRead: {
            /** Id */
            id: string;
            /** Name */
            name?: string | null;
            /** Description */
            description?: string | null;
            /** Project Type */
            project_type?: string | null;
            /** Workspace Id */
            workspace_id?: string | null;
            /** Team Id */
            team_id?: string | null;
            /** Manager Id */
            manager_id?: string | null;
            /** Status */
            status?: string | null;
            /** Start Date */
            start_date?: string | null;
            /** End Date */
            end_date?: string | null;
            /** Is Continuous */
            is_continuous?: boolean | null;
            /** Color */
            color?: string | null;
            /** Icon */
            icon?: string | null;
        };
        /** ProjectUpdate */
        ProjectUpdate: {
            /** Name */
            name?: string | null;
            /** Description */
            description?: string | null;
            /** Project Type */
            project_type?: ("album_ep" | "event" | "general") | null;
            /** Color */
            color?: string | null;
            /** Icon */
            icon?: string | null;
            /** Start Date */
            start_date?: string | null;
            /** End Date */
            end_date?: string | null;
            /** Is Continuous */
            is_continuous?: boolean | null;
            /** Manager Id */
            manager_id?: string | null;
            /** Status */
            status?: ("active" | "archived" | "closed") | null;
            /** Team Id */
            team_id?: string | null;
        };
        /** PurchaseReceiptLineRead */
        PurchaseReceiptLineRead: {
            /** Id */
            id: string;
            /** Request Line Id */
            request_line_id?: string | null;
            /** Item Id */
            item_id?: string | null;
            /** Item Name */
            item_name?: string | null;
            /** Quantity */
            quantity?: number | null;
        };
        /** PurchaseReceiptLineWrite */
        PurchaseReceiptLineWrite: {
            /** Request Line Id */
            request_line_id?: string | null;
            /** Quantity */
            quantity?: number | null;
            /** Note */
            note?: string | null;
        };
        /** PurchaseReceiptRead */
        PurchaseReceiptRead: {
            /** Id */
            id: string;
            /** Request Id */
            request_id?: string | null;
            /** Request Status */
            request_status?: string | null;
            /** Status */
            status?: string | null;
            /** Notes */
            notes?: string | null;
            /** Rejection Reason */
            rejection_reason?: string | null;
            /** Submitted At */
            submitted_at?: string | null;
            /** Confirmed At */
            confirmed_at?: string | null;
            /** Lines */
            lines: components["schemas"]["PurchaseReceiptLineRead"][];
        };
        /** PurchaseReceiptWrite */
        PurchaseReceiptWrite: {
            /** Request Id */
            request_id?: string | null;
            /** Notes */
            notes?: string | null;
            /** Lines */
            lines?: components["schemas"]["PurchaseReceiptLineWrite"][] | null;
        };
        /** PurchaseRequestLineRead */
        PurchaseRequestLineRead: {
            /** Id */
            id: string;
            /** Item Id */
            item_id?: string | null;
            /** Item Name */
            item_name?: string | null;
            /** Item Code */
            item_code?: string | null;
            /** Unit */
            unit?: string | null;
            /** Quantity */
            quantity?: number | null;
            /** Received Quantity */
            received_quantity: number;
            /** Note */
            note?: string | null;
        };
        /** PurchaseRequestLineWrite */
        PurchaseRequestLineWrite: {
            /** Item Id */
            item_id?: string | null;
            /** Quantity */
            quantity?: number | null;
            /** Note */
            note?: string | null;
        };
        /** PurchaseRequestRead */
        PurchaseRequestRead: {
            /** Id */
            id: string;
            /** Requester Id */
            requester_id?: string | null;
            /** Status */
            status?: string | null;
            /** Progress */
            progress?: string | null;
            /** Notes */
            notes?: string | null;
            /** Rejection Reason */
            rejection_reason?: string | null;
            /** Submitted At */
            submitted_at?: string | null;
            /** Approved At */
            approved_at?: string | null;
            /** Lines */
            lines: components["schemas"]["PurchaseRequestLineRead"][];
        };
        /** PurchaseRequestWrite */
        PurchaseRequestWrite: {
            /** Notes */
            notes?: string | null;
            /** Lines */
            lines?: components["schemas"]["PurchaseRequestLineWrite"][] | null;
        };
        /**
         * QueryOptionsRequest
         * @description Request model for query-options endpoint.
         */
        QueryOptionsRequest: {
            /**
             * Key
             * @description Query key identifier
             */
            key: string;
            /**
             * Entity
             * @description Entity name
             */
            entity: string;
            /**
             * Field
             * @description Field name
             */
            field?: string | null;
            /**
             * Form State
             * @description Form state context
             */
            form_state?: Record<string, never> | null;
            /**
             * Static Params
             * @description Static parameters
             */
            static_params?: Record<string, never> | null;
        };
        /** ResourceBookingCreate */
        ResourceBookingCreate: {
            /** Resource Id */
            resource_id: string;
            /** Event Id */
            event_id?: string | null;
            /** Occurrence Id */
            occurrence_id?: string | null;
        };
        /** RoleCreate */
        RoleCreate: {
            /**
             * Name
             * @description Role name is required
             */
            name: string;
            /**
             * Description
             * @description Role description
             */
            description?: string | null;
            /**
             * Is Active
             * @default true
             */
            is_active: boolean | null;
        };
        /**
         * RoleListItem
         * @description Row shape for the admin role list. Same fields as RoleRead.
         */
        RoleListItem: {
            /**
             * Name
             * @description Role name is required
             */
            name: string;
            /**
             * Description
             * @description Role description
             */
            description?: string | null;
            /** Id */
            id: string;
            /** Code */
            code: string;
            /** Is Active */
            is_active: boolean;
            /**
             * Is Builtin
             * @default false
             */
            is_builtin: boolean;
            /**
             * Permissions
             * @default []
             */
            permissions: components["schemas"]["RolePermissionRead"][];
        };
        /** RolePermissionRead */
        RolePermissionRead: {
            /** Id */
            id: string;
            /** Entity Name */
            entity_name: string;
            /** Can Read */
            can_read: boolean;
            /** Can Create */
            can_create: boolean;
            /** Can Update */
            can_update: boolean;
            /** Can Delete */
            can_delete: boolean;
            /** In Sidebar */
            in_sidebar: boolean;
        };
        /** RoleRead */
        RoleRead: {
            /**
             * Name
             * @description Role name is required
             */
            name: string;
            /**
             * Description
             * @description Role description
             */
            description?: string | null;
            /** Id */
            id: string;
            /** Code */
            code: string;
            /** Is Active */
            is_active: boolean;
            /**
             * Is Builtin
             * @default false
             */
            is_builtin: boolean;
            /**
             * Permissions
             * @default []
             */
            permissions: components["schemas"]["RolePermissionRead"][];
        };
        /** RoleUpdate */
        RoleUpdate: {
            /** Name */
            name?: string | null;
            /** Description */
            description?: string | null;
            /** Is Active */
            is_active?: boolean | null;
        };
        /** RunEmployee */
        RunEmployee: {
            /** Id */
            id: string;
            /** Full Name */
            full_name: string;
            /** Is Monthly */
            is_monthly: boolean;
            /** Is Task Based */
            is_task_based: boolean;
        };
        /** RunSummary */
        RunSummary: {
            /** Gross Pay */
            gross_pay: string;
            /** Total Deductions */
            total_deductions: string;
            /** Net Pay */
            net_pay: string;
            /** Anomalies */
            anomalies: Record<string, never>[];
        };
        /** RunTaskRow */
        RunTaskRow: {
            /** Task Id */
            task_id: string;
            /** Task Name */
            task_name: string;
            /** Project Name */
            project_name?: string | null;
            /** Approved By */
            approved_by?: string | null;
            /** Approved At */
            approved_at?: string | null;
            /** Amount */
            amount: string;
            /** Included */
            included: boolean;
            /** Carried Over */
            carried_over: boolean;
            /** Included By */
            included_by?: string | null;
            /** Included At */
            included_at?: string | null;
            /** Inclusion Reason */
            inclusion_reason?: string | null;
        };
        /** ScheduleSeriesCreate */
        ScheduleSeriesCreate: {
            /** Title */
            title: string;
            /** Description */
            description?: string | null;
            /**
             * Event Type
             * @default lesson
             * @enum {string}
             */
            event_type: "lesson" | "recording" | "event";
            /** Project Id */
            project_id?: string | null;
            /** Workspace Id */
            workspace_id?: string | null;
            /** Team Id */
            team_id?: string | null;
            /**
             * Starts At
             * Format: date-time
             */
            starts_at: string;
            /**
             * Ends At
             * Format: date-time
             */
            ends_at: string;
            /**
             * Until Date
             * Format: date
             */
            until_date: string;
            /**
             * Frequency
             * @enum {string}
             */
            frequency: "daily" | "weekly" | "monthly";
            /**
             * Interval
             * @default 1
             */
            interval: number;
            /** Weekdays */
            weekdays?: number[];
            /** Timezone */
            timezone?: string | null;
            /**
             * Artist Portal Visible
             * @default false
             */
            artist_portal_visible: boolean;
            /** Resource Id */
            resource_id?: string | null;
        };
        /** SetupAdminRequest */
        SetupAdminRequest: {
            /** Username */
            username: string;
            /**
             * Email
             * Format: email
             */
            email: string;
            /** Full Name */
            full_name: string;
            /** Password */
            password: string;
            /**
             * Run Seeds
             * @description When true, seeds roles, workflow states/actions, and reference data after admin creation.
             * @default true
             */
            run_seeds: boolean;
        };
        /** StateCreate */
        StateCreate: {
            /** Label */
            label: string;
            /**
             * Color
             * @default neutral
             */
            color: string | null;
        };
        /** StateLinkInput */
        StateLinkInput: {
            /** State Id */
            state_id: string;
            /**
             * Is Initial
             * @default false
             */
            is_initial: boolean;
            /** Sort Order */
            sort_order?: number | null;
            /** Visual Config */
            visual_config?: Record<string, never> | null;
        };
        /** StateUpdate */
        StateUpdate: {
            /** Label */
            label?: string | null;
            /** Color */
            color?: string | null;
        };
        /** StatusOnly */
        StatusOnly: {
            /**
             * Status
             * @constant
             */
            status: "success";
        };
        /** SubscribeBody */
        SubscribeBody: {
            /** Catalog Id */
            catalog_id: string;
        };
        /** TagCreate */
        TagCreate: {
            /** Name */
            name: string;
            /**
             * Color
             * @description Hex color, e.g. #3b82f6
             */
            color?: string | null;
        };
        /** TaskApprovalCreate */
        TaskApprovalCreate: {
            /**
             * Decision
             * @enum {string}
             */
            decision: "approved" | "rejected" | "needs_revision";
            /** Remarks */
            remarks?: string | null;
        };
        /** TaskApprovalRead */
        TaskApprovalRead: {
            /** Id */
            id: string;
            /** Task Submission Id */
            task_submission_id?: string | null;
            /** Idx */
            idx?: number | null;
            /** Approver Id */
            approver_id?: string | null;
            /** Decision */
            decision?: string | null;
            /** Remarks */
            remarks?: string | null;
            /** Decided At */
            decided_at?: string | null;
        };
        /** TaskAssignmentCreate */
        TaskAssignmentCreate: {
            /** User Id */
            user_id: string;
        };
        /** TaskAssignmentRead */
        TaskAssignmentRead: {
            /** Id */
            id: string;
            /** Task Id */
            task_id?: string | null;
            /** Idx */
            idx?: number | null;
            /** User Id */
            user_id?: string | null;
            /** Assigned By */
            assigned_by?: string | null;
            /** Assigned At */
            assigned_at?: string | null;
            /** Unassigned At */
            unassigned_at?: string | null;
            /** Is Active */
            is_active?: boolean | null;
            /** Status */
            status?: string | null;
        };
        /** TaskCategoryCreate */
        TaskCategoryCreate: {
            /** Name */
            name: string;
            /** Color */
            color?: string | null;
            /** Icon */
            icon?: string | null;
        };
        /**
         * TaskCategoryListItem
         * @description Row shape for category lists. Same fields as TaskCategoryRead.
         */
        TaskCategoryListItem: {
            /** Id */
            id: string;
            /** Name */
            name?: string | null;
            /** Color */
            color?: string | null;
            /** Icon */
            icon?: string | null;
        };
        /** TaskCategoryUpdate */
        TaskCategoryUpdate: {
            /** Name */
            name?: string | null;
            /** Color */
            color?: string | null;
            /** Icon */
            icon?: string | null;
        };
        /** TaskCreate */
        TaskCreate: {
            /** Title */
            title: string;
            /** Description */
            description?: string | null;
            /**
             * Priority
             * @default medium
             * @enum {string}
             */
            priority: "low" | "medium" | "high" | "urgent";
            /** Due Date */
            due_date?: string | null;
            /** Category Id */
            category_id?: string | null;
            /** Project Id */
            project_id: string;
            /** Task Type Id */
            task_type_id: string;
        };
        /** TaskDeliverable */
        TaskDeliverable: {
            /** Submission Mode */
            submission_mode: string;
            /** Deliverable Url */
            deliverable_url?: string | null;
            /** Deliverable Content */
            deliverable_content?: string | null;
            /** Deliverable Version */
            deliverable_version?: number | null;
            /** Has Deliverable */
            has_deliverable: boolean;
        };
        /** TaskLinkCreate */
        TaskLinkCreate: {
            /** Url */
            url: string;
            /** Label */
            label?: string | null;
        };
        /**
         * TaskLinkListItem
         * @description Row shape for link lists. Same fields as TaskLinkRead.
         */
        TaskLinkListItem: {
            /** Id */
            id: string;
            /** Task Id */
            task_id?: string | null;
            /** Url */
            url?: string | null;
            /** Label */
            label?: string | null;
        };
        /** TaskLinkRead */
        TaskLinkRead: {
            /** Id */
            id: string;
            /** Task Id */
            task_id?: string | null;
            /** Url */
            url?: string | null;
            /** Label */
            label?: string | null;
        };
        /** TaskLinkUpdate */
        TaskLinkUpdate: {
            /** Url */
            url?: string | null;
            /** Label */
            label?: string | null;
        };
        /**
         * TaskListItem
         * @description Row for the task table: the task plus its assignee and deliverable summary.
         */
        TaskListItem: {
            /** Id */
            id: string;
            /** Workspace Id */
            workspace_id?: string | null;
            /** Project Id */
            project_id?: string | null;
            /** Task Type Id */
            task_type_id?: string | null;
            /** Category Id */
            category_id?: string | null;
            /** Title */
            title?: string | null;
            /** Description */
            description?: string | null;
            /** Priority */
            priority?: string | null;
            /** Status */
            status?: string | null;
            /** Workflow State */
            workflow_state?: string | null;
            /** Due Date */
            due_date?: string | null;
            /** Payroll Period Id */
            payroll_period_id?: string | null;
            /**
             * Payroll Locked
             * @default false
             */
            payroll_locked: boolean;
            /**
             * Links
             * @default []
             */
            links: components["schemas"]["TaskLinkRead"][];
            /** Created By */
            created_by?: string | null;
            /** Created At */
            created_at?: string | null;
            /** Updated At */
            updated_at?: string | null;
            /** Assignee User Id */
            assignee_user_id?: string | null;
            /** Assignee Name */
            assignee_name?: string | null;
            deliverable?: components["schemas"]["TaskDeliverable"] | null;
        };
        /**
         * TaskListPage
         * @description Response of the task list endpoints: one TaskListItem row per task.
         */
        TaskListPage: {
            /** Status */
            status: string;
            /** Data */
            data: components["schemas"]["TaskListItem"][];
            /** Total */
            total: number;
            /** Page */
            page: number;
            /** Page Size */
            page_size: number;
        };
        /**
         * TaskRead
         * @description The task as returned to clients. Derived fields are server-computed and read-only.
         *
         *     Pay amounts, payslip data, and payroll fields other than the period id never appear here.
         */
        TaskRead: {
            /** Id */
            id: string;
            /** Workspace Id */
            workspace_id?: string | null;
            /** Project Id */
            project_id?: string | null;
            /** Task Type Id */
            task_type_id?: string | null;
            /** Category Id */
            category_id?: string | null;
            /** Title */
            title?: string | null;
            /** Description */
            description?: string | null;
            /** Priority */
            priority?: string | null;
            /** Status */
            status?: string | null;
            /** Workflow State */
            workflow_state?: string | null;
            /** Due Date */
            due_date?: string | null;
            /** Payroll Period Id */
            payroll_period_id?: string | null;
            /**
             * Payroll Locked
             * @default false
             */
            payroll_locked: boolean;
            /**
             * Links
             * @default []
             */
            links: components["schemas"]["TaskLinkRead"][];
            /** Created By */
            created_by?: string | null;
            /** Created At */
            created_at?: string | null;
            /** Updated At */
            updated_at?: string | null;
        };
        /** TaskSubmissionCreate */
        TaskSubmissionCreate: {
            /** Notes */
            notes?: string | null;
            /** External Link */
            external_link?: string | null;
            /** Content */
            content?: string | null;
            /** Task Assignment Id */
            task_assignment_id: string;
        };
        /**
         * TaskSubmissionListItem
         * @description Row shape for submission lists. Same fields as TaskSubmissionRead.
         */
        TaskSubmissionListItem: {
            /** Id */
            id: string;
            /** Task Assignment Id */
            task_assignment_id?: string | null;
            /** Version */
            version?: number | null;
            /** Previous Submission Id */
            previous_submission_id?: string | null;
            /** Notes */
            notes?: string | null;
            /** Status */
            status?: string | null;
            /** Submitted By */
            submitted_by?: string | null;
            /** Submitted At */
            submitted_at?: string | null;
            /** Created At */
            created_at?: string | null;
            /** External Link */
            external_link?: string | null;
            /** Content */
            content?: string | null;
        };
        /** TaskSubmissionRead */
        TaskSubmissionRead: {
            /** Id */
            id: string;
            /** Task Assignment Id */
            task_assignment_id?: string | null;
            /** Version */
            version?: number | null;
            /** Previous Submission Id */
            previous_submission_id?: string | null;
            /** Notes */
            notes?: string | null;
            /** Status */
            status?: string | null;
            /** Submitted By */
            submitted_by?: string | null;
            /** Submitted At */
            submitted_at?: string | null;
            /** Created At */
            created_at?: string | null;
            /** External Link */
            external_link?: string | null;
            /** Content */
            content?: string | null;
        };
        /** TaskSummaryRead */
        TaskSummaryRead: {
            /** Task Id */
            task_id: string;
            /** Assignee User Id */
            assignee_user_id?: string | null;
            /** Assignee Name */
            assignee_name?: string | null;
            /** Submission Mode */
            submission_mode: string;
            /** Deliverable Url */
            deliverable_url?: string | null;
            /** Deliverable Content */
            deliverable_content?: string | null;
            /** Deliverable Version */
            deliverable_version?: number | null;
            /** Has Deliverable */
            has_deliverable: boolean;
        };
        /** TaskToggle */
        TaskToggle: {
            /** Task Id */
            task_id: string;
            /** Included */
            included: boolean;
            /** Reason */
            reason?: string | null;
        };
        /** TaskTypeCreate */
        TaskTypeCreate: {
            /** Name */
            name: string;
            /** Description */
            description?: string | null;
            /**
             * Unit
             * @enum {string}
             */
            unit: "per_task" | "per_hour" | "per_deliverable" | "per_unit";
            /**
             * Requires Approval
             * @default true
             */
            requires_approval: boolean;
            /**
             * Submission Mode
             * @default link
             * @enum {string}
             */
            submission_mode: "link" | "text";
        };
        /**
         * TaskTypeListItem
         * @description Row shape for task type lists. Same fields as TaskTypeRead.
         */
        TaskTypeListItem: {
            /** Id */
            id: string;
            /** Name */
            name?: string | null;
            /** Description */
            description?: string | null;
            /** Unit */
            unit?: string | null;
            /** Requires Approval */
            requires_approval?: boolean | null;
            /** Submission Mode */
            submission_mode?: string | null;
        };
        /** TaskTypeUpdate */
        TaskTypeUpdate: {
            /** Name */
            name?: string | null;
            /** Description */
            description?: string | null;
            /** Unit */
            unit?: ("per_task" | "per_hour" | "per_deliverable" | "per_unit") | null;
            /** Requires Approval */
            requires_approval?: boolean | null;
            /** Submission Mode */
            submission_mode?: ("link" | "text") | null;
        };
        /**
         * TaskUpdate
         * @description Editable task fields. Status changes go through the workflow endpoints.
         */
        TaskUpdate: {
            /** Title */
            title?: string | null;
            /** Description */
            description?: string | null;
            /** Priority */
            priority?: ("low" | "medium" | "high" | "urgent") | null;
            /** Due Date */
            due_date?: string | null;
            /** Category Id */
            category_id?: string | null;
        };
        /** TasksIn */
        TasksIn: {
            /** Tasks */
            tasks: components["schemas"]["TaskToggle"][];
        };
        /**
         * ThemeUpdate
         * @description Request model for updating theme preference.
         */
        ThemeUpdate: {
            /** Theme */
            theme?: string | null;
        };
        /** TransitionCreateInput */
        TransitionCreateInput: {
            /** From State Id */
            from_state_id: string;
            /** Action Id */
            action_id: string;
            /** To State Id */
            to_state_id: string;
            /** Allowed Roles */
            allowed_roles?: string[] | null;
            /** Source Handle */
            source_handle?: string | null;
            /** Target Handle */
            target_handle?: string | null;
            /** Visual Config */
            visual_config?: Record<string, never> | null;
        };
        /** TransitionInput */
        TransitionInput: {
            /** From State Link Id */
            from_state_link_id: string;
            /** Action Id */
            action_id: string;
            /** To State Link Id */
            to_state_link_id: string;
            /** Allowed Roles */
            allowed_roles?: string[] | null;
            /** Source Handle */
            source_handle?: string | null;
            /** Target Handle */
            target_handle?: string | null;
        };
        /** UpdateEntityRequest */
        UpdateEntityRequest: {
            /** Data */
            data: Record<string, never>;
            /** Children */
            children?: {
                [key: string]: Record<string, never>;
            } | null;
        };
        /** UserCreate */
        UserCreate: {
            /** Username */
            username: string;
            /** Full Name */
            full_name: string;
            /** First Name */
            first_name?: string | null;
            /** Last Name */
            last_name?: string | null;
            /** Contact Number */
            contact_number?: string | null;
            /** Department */
            department?: string | null;
            /** Site */
            site?: string | null;
            /** Employee Id */
            employee_id?: string | null;
            /**
             * Email
             * Format: email
             */
            email: string;
            /**
             * Password
             * @description Password policy: minimum length
             */
            password: string;
            /**
             * Is Active
             * @default true
             */
            is_active: boolean | null;
            /**
             * Is Superuser
             * @default false
             */
            is_superuser: boolean | null;
            /**
             * Role Ids
             * @default []
             */
            role_ids: string[] | null;
        };
        /**
         * UserListItem
         * @description Row shape for the admin user list. Same fields as UserRead; no password or hash.
         */
        UserListItem: {
            /** Username */
            username: string;
            /** Full Name */
            full_name: string;
            /** First Name */
            first_name?: string | null;
            /** Last Name */
            last_name?: string | null;
            /** Contact Number */
            contact_number?: string | null;
            /** Department */
            department?: string | null;
            /** Site */
            site?: string | null;
            /** Employee Id */
            employee_id?: string | null;
            /** Id */
            id: string;
            /** Email */
            email: string;
            /** Is Active */
            is_active: boolean;
            /** Is Superuser */
            is_superuser: boolean;
            /**
             * Roles
             * @default []
             */
            roles: components["schemas"]["UserRoleRead"][];
        };
        /** UserListPage */
        UserListPage: {
            /** Users */
            users: components["schemas"]["UserListItem"][];
            /** Total */
            total: number;
            /** Page */
            page: number;
            /** Page Size */
            page_size: number;
            /** Skip */
            skip: number;
            /** Limit */
            limit: number;
        };
        /** UserRead */
        UserRead: {
            /** Username */
            username: string;
            /** Full Name */
            full_name: string;
            /** First Name */
            first_name?: string | null;
            /** Last Name */
            last_name?: string | null;
            /** Contact Number */
            contact_number?: string | null;
            /** Department */
            department?: string | null;
            /** Site */
            site?: string | null;
            /** Employee Id */
            employee_id?: string | null;
            /** Id */
            id: string;
            /** Email */
            email: string;
            /** Is Active */
            is_active: boolean;
            /** Is Superuser */
            is_superuser: boolean;
            /**
             * Roles
             * @default []
             */
            roles: components["schemas"]["UserRoleRead"][];
        };
        /** UserRoleAssign */
        UserRoleAssign: {
            /** Role Id */
            role_id: string;
        };
        /** UserRoleRead */
        UserRoleRead: {
            /** Id */
            id: string;
            /** Code */
            code: string;
            /** Name */
            name: string;
        };
        /** UserUpdate */
        UserUpdate: {
            /** Username */
            username?: string | null;
            /** Email */
            email?: string | null;
            /** Full Name */
            full_name?: string | null;
            /** Password */
            password?: string | null;
            /** First Name */
            first_name?: string | null;
            /** Last Name */
            last_name?: string | null;
            /** Contact Number */
            contact_number?: string | null;
            /** Department */
            department?: string | null;
            /** Site */
            site?: string | null;
            /** Employee Id */
            employee_id?: string | null;
            /** Is Active */
            is_active?: boolean | null;
            /** Is Superuser */
            is_superuser?: boolean | null;
            /** Role Ids */
            role_ids?: string[] | null;
        };
        /** ValidationError */
        ValidationError: {
            /** Location */
            loc: (string | number)[];
            /** Message */
            msg: string;
            /** Error Type */
            type: string;
        };
        /** VisualConfigUpdate */
        VisualConfigUpdate: {
            /** Visual Config */
            visual_config?: Record<string, never> | null;
        };
        /** WorkflowActionWrite */
        WorkflowActionWrite: {
            /** Action */
            action?: string | null;
            /** Reason */
            reason?: string | null;
        };
        /** WorkflowCreate */
        WorkflowCreate: {
            /** Name */
            name: string;
            /**
             * Target Entity
             * @default task
             */
            target_entity: string;
            /** Workspace Id */
            workspace_id?: string | null;
            /**
             * Is Active
             * @default true
             */
            is_active: boolean;
            /**
             * Is Default
             * @default false
             */
            is_default: boolean;
            /**
             * State Links
             * @default []
             */
            state_links: components["schemas"]["StateLinkInput"][];
            /**
             * Transitions
             * @default []
             */
            transitions: components["schemas"]["TransitionCreateInput"][];
        };
        /** WorkflowLayoutUpdate */
        WorkflowLayoutUpdate: {
            /** Layout */
            layout: Record<string, never>[];
        };
        /** WorkflowRequest */
        WorkflowRequest: {
            /** Action */
            action: string;
            /** Id */
            id?: string | null;
            /** Record Id */
            record_id?: string | null;
        };
        /** WorkflowUpdate */
        WorkflowUpdate: {
            /** Name */
            name?: string | null;
            /** Is Active */
            is_active?: boolean | null;
            /** Is Default */
            is_default?: boolean | null;
            /** State Links */
            state_links?: components["schemas"]["StateLinkInput"][] | null;
            /** Transitions */
            transitions?: components["schemas"]["TransitionCreateInput"][] | null;
        };
        /** WorkspaceCapabilities */
        WorkspaceCapabilities: {
            /** Can View All Workspaces */
            can_view_all_workspaces: boolean;
            /** Can Manage Active Workspace */
            can_manage_active_workspace: boolean;
            /** Can Manage Payroll */
            can_manage_payroll: boolean;
            /** Can View Global Schedule */
            can_view_global_schedule: boolean;
            /** Can View Hr Directory */
            can_view_hr_directory: boolean;
            /** Is System Admin */
            is_system_admin: boolean;
        };
        /** WorkspaceContextRead */
        WorkspaceContextRead: {
            /** Active Workspace Id */
            active_workspace_id?: string | null;
            /** Home Workspace Id */
            home_workspace_id?: string | null;
            /** Is Global */
            is_global: boolean;
            /** Can Manage */
            can_manage: boolean;
            capabilities: components["schemas"]["WorkspaceCapabilities"];
            /**
             * Manageable Workspaces
             * @default []
             */
            manageable_workspaces: components["schemas"]["WorkspaceSummary"][];
            /**
             * Workspaces
             * @default []
             */
            workspaces: components["schemas"]["WorkspaceSummary"][];
        };
        /** WorkspaceContextRequest */
        WorkspaceContextRequest: {
            /** Workspace Id */
            workspace_id?: string | null;
        };
        /**
         * WorkspaceListItem
         * @description Row shape for the workspace list. Same fields as WorkspaceRead.
         */
        WorkspaceListItem: {
            /** Name */
            name: string;
            /** Slug */
            slug: string;
            /** Color */
            color: string;
            /** Timezone */
            timezone: string;
            /** Is Active */
            is_active: boolean;
            /** Id */
            id: string;
        };
        /** WorkspaceMembershipRead */
        WorkspaceMembershipRead: {
            /** Id */
            id: string;
            /** Workspace Id */
            workspace_id: string;
            /** User Id */
            user_id: string;
            /** Membership Role */
            membership_role: string;
            /** Is Home */
            is_home: boolean;
            /** Is Active */
            is_active?: boolean | null;
        };
        /** WorkspaceRead */
        WorkspaceRead: {
            /** Name */
            name: string;
            /** Slug */
            slug: string;
            /** Color */
            color: string;
            /** Timezone */
            timezone: string;
            /** Is Active */
            is_active: boolean;
            /** Id */
            id: string;
        };
        /** WorkspaceResourceCreate */
        WorkspaceResourceCreate: {
            /** Name */
            name: string;
            /**
             * Resource Type
             * @enum {string}
             */
            resource_type: "room" | "equipment" | "instructor" | "other";
            /** Description */
            description?: string | null;
            /** Workspace Id */
            workspace_id?: string | null;
        };
        /** WorkspaceResourceUpdate */
        WorkspaceResourceUpdate: {
            /** Name */
            name?: string | null;
            /** Is Active */
            is_active?: boolean | null;
        };
        /** WorkspaceSummary */
        WorkspaceSummary: {
            /** Name */
            name: string;
            /** Slug */
            slug: string;
            /** Color */
            color: string;
            /** Timezone */
            timezone: string;
            /** Is Active */
            is_active: boolean;
            /** Id */
            id: string;
            /** Membership Role */
            membership_role?: string | null;
            /**
             * Is Home
             * @default false
             */
            is_home: boolean;
            /**
             * Can Manage
             * @default false
             */
            can_manage: boolean;
        };
        /** WorkspaceTeamCreate */
        WorkspaceTeamCreate: {
            /** Name */
            name: string;
            /** Slug */
            slug: string;
        };
        /** WorkspaceTeamRead */
        WorkspaceTeamRead: {
            /** Id */
            id: string;
            /** Workspace Id */
            workspace_id: string;
            /** Name */
            name: string;
            /** Slug */
            slug: string;
        };
        /** WorkspaceUpdate */
        WorkspaceUpdate: {
            /** Color */
            color?: string | null;
            /** Timezone */
            timezone?: string | null;
            /** Is Active */
            is_active?: boolean | null;
        };
    };
    responses: never;
    parameters: never;
    requestBodies: never;
    headers: never;
    pathItems: never;
}
export type $defs = Record<string, never>;
export interface operations {
    create_entity_api_entity__entity__post: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                entity: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["CreateEntityRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    update_entity_api_entity__entity___id__put: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                entity: string;
                id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["UpdateEntityRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    delete_entity_api_entity__entity___id__delete: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                entity: string;
                id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    collection_action_api_entity__entity__actions__action_name__post: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                entity: string;
                action_name: string;
            };
            cookie?: never;
        };
        requestBody?: {
            content: {
                "application/json": components["schemas"]["CollectionActionRequest"] | null;
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    bulk_delete_entity_api_entity__entity__bulk_delete_post: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                entity: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["BulkDeleteRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    get_entity_list_api_entity__entity__list_get: {
        parameters: {
            query?: {
                page?: number;
                page_size?: number;
                sort_field?: string | null;
                sort_order?: string;
                filter_field?: string | null;
                filter_value?: string | null;
                /** @description JSON array of filter clauses — see FilterClause contract */
                filters?: string | null;
                enrich_links?: boolean;
                fields?: string;
            };
            header?: {
                authorization?: string | null;
            };
            path: {
                entity: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    get_entity_detail_api_entity__entity__detail__id__get: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                entity: string;
                id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    get_entity_schema_api_entity__entity__schema_get: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                entity: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    get_workflow_progress_api_entity__entity___record_id__workflow_progress_get: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                entity: string;
                record_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    workflow_action_api_entity__entity__workflow_post: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                entity: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["WorkflowRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    document_action_api_entity__entity___id__action__action_name__post: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                entity: string;
                id: string;
                action_name: string;
            };
            cookie?: never;
        };
        requestBody?: {
            content: {
                "application/json": components["schemas"]["DocumentActionRequest"] | null;
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    get_audit_trail_api_entity__entity___record_id__audit_get: {
        parameters: {
            query?: {
                page?: number;
                page_size?: number;
            };
            header?: {
                authorization?: string | null;
            };
            path: {
                entity: string;
                record_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    print_preview_api_entity__entity___record_id__print_get: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                entity: string;
                record_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    print_pdf_api_entity__entity___record_id__print_pdf_get: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                entity: string;
                record_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    get_grouped_options_api_entity__child_entity__grouped_options_get: {
        parameters: {
            query: {
                parent_entity: string;
                child_parent_fk_field: string;
                search?: string | null;
                limit?: number;
            };
            header?: {
                authorization?: string | null;
            };
            path: {
                child_entity: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    get_entity_options_api_entity__entity__options_get: {
        parameters: {
            query?: {
                search?: string | null;
                limit?: number;
                filters?: string | null;
            };
            header?: {
                authorization?: string | null;
            };
            path: {
                entity: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    post_query_options_api_entity_query_options_post: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["QueryOptionsRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    get_entity_prefill_api_entity__entity__prefill_get: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                entity: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    get_child_records_api_entity__entity___record_id__children__child_entity__get: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                entity: string;
                record_id: string;
                child_entity: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    bulk_save_child_records_api_entity__entity___record_id__children__child_entity__bulk_save_post: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                entity: string;
                record_id: string;
                child_entity: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["BulkChildRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    list_attachments_api_entity__entity___record_id__attachments_get: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                entity: string;
                record_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    upload_attachment_api_entity__entity___record_id__attachments_post: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                entity: string;
                record_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "multipart/form-data": components["schemas"]["Body_upload_attachment_api_entity__entity___record_id__attachments_post"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    download_attachment_api_entity__entity___record_id__attachments__attachment_id__download_get: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                entity: string;
                record_id: string;
                attachment_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    view_attachment_api_entity__entity___record_id__attachments__attachment_id__view_get: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                entity: string;
                record_id: string;
                attachment_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    delete_attachment_api_entity__entity___record_id__attachments__attachment_id__delete: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                entity: string;
                record_id: string;
                attachment_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    get_entity_tree_api_entity__entity__tree_get: {
        parameters: {
            query?: {
                /** @description Override parent field */
                parent_field?: string | null;
                /** @description Override title field */
                title_field?: string | null;
            };
            header?: {
                authorization?: string | null;
            };
            path: {
                entity: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": Record<string, never>;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    get_fetch_from_fields_api_entity__entity__fetch_from__record_id__get: {
        parameters: {
            query: {
                /** @description Comma-separated list of field names to return */
                fields: string;
            };
            header?: {
                authorization?: string | null;
            };
            path: {
                entity: string;
                record_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    get_modules_api_meta_modules_get: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    get_meta_list_api_meta_get: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    reload_meta_api_meta_reload_post: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    login_api_auth_login_post: {
        parameters: {
            query?: never;
            header?: {
                "X-Workspace-ID"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/x-www-form-urlencoded": components["schemas"]["Body_login_api_auth_login_post"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    boot_session_api_auth_boot_get: {
        parameters: {
            query?: never;
            header?: {
                "X-Workspace-ID"?: string | null;
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    boot_info_api_auth_boot_post: {
        parameters: {
            query?: never;
            header?: {
                "X-Workspace-ID"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/x-www-form-urlencoded": components["schemas"]["Body_boot_info_api_auth_boot_post"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    refresh_token_api_auth_refresh_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
        };
    };
    logout_api_auth_logout_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
        };
    };
    validate_token_api_auth_validate_get: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    auth_me_api_auth_me_get: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    get_workflow_transitions_api_workflow__entity__transitions_get: {
        parameters: {
            query?: {
                current_state?: string | null;
                record_id?: string | null;
            };
            header?: {
                authorization?: string | null;
                "X-Workspace-ID"?: string | null;
            };
            path: {
                entity: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    list_states_api_workflow_states_get: {
        parameters: {
            query?: never;
            header?: {
                "X-Workspace-ID"?: string | null;
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    create_state_api_workflow_states_post: {
        parameters: {
            query?: never;
            header?: {
                "X-Workspace-ID"?: string | null;
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["StateCreate"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    update_state_api_workflow_states__state_id__put: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                state_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["StateUpdate"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    delete_state_api_workflow_states__state_id__delete: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                state_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    list_actions_api_workflow_actions_get: {
        parameters: {
            query?: never;
            header?: {
                "X-Workspace-ID"?: string | null;
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    create_action_api_workflow_actions_post: {
        parameters: {
            query?: never;
            header?: {
                "X-Workspace-ID"?: string | null;
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["ActionCreate"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    update_action_api_workflow_actions__action_id__put: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                action_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["ActionUpdate"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    delete_action_api_workflow_actions__action_id__delete: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                action_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    list_workflows_api_workflow_get: {
        parameters: {
            query?: {
                page?: number;
                page_size?: number;
                search?: string | null;
                is_active?: boolean[] | null;
            };
            header?: {
                "X-Workspace-ID"?: string | null;
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    create_workflow_api_workflow_post: {
        parameters: {
            query?: never;
            header?: {
                "X-Workspace-ID"?: string | null;
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["WorkflowCreate"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    get_workflow_api_workflow__workflow_id__get: {
        parameters: {
            query?: never;
            header?: {
                "X-Workspace-ID"?: string | null;
                authorization?: string | null;
            };
            path: {
                workflow_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    update_workflow_api_workflow__workflow_id__put: {
        parameters: {
            query?: never;
            header?: {
                "X-Workspace-ID"?: string | null;
                authorization?: string | null;
            };
            path: {
                workflow_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["WorkflowUpdate"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    delete_workflow_api_workflow__workflow_id__delete: {
        parameters: {
            query?: never;
            header?: {
                "X-Workspace-ID"?: string | null;
                authorization?: string | null;
            };
            path: {
                workflow_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    get_workflow_by_entity_api_workflow_by_entity__target_entity__get: {
        parameters: {
            query?: never;
            header?: {
                "X-Workspace-ID"?: string | null;
                authorization?: string | null;
            };
            path: {
                target_entity: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    add_state_to_workflow_api_workflow__workflow_id__states_post: {
        parameters: {
            query?: never;
            header?: {
                "X-Workspace-ID"?: string | null;
                authorization?: string | null;
            };
            path: {
                workflow_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["StateLinkInput"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    update_state_link_api_workflow__workflow_id__states__state_link_id__put: {
        parameters: {
            query?: never;
            header?: {
                "X-Workspace-ID"?: string | null;
                authorization?: string | null;
            };
            path: {
                workflow_id: string;
                state_link_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["StateLinkInput"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    remove_state_from_workflow_api_workflow__workflow_id__states__state_link_id__delete: {
        parameters: {
            query?: never;
            header?: {
                "X-Workspace-ID"?: string | null;
                authorization?: string | null;
            };
            path: {
                workflow_id: string;
                state_link_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    set_initial_state_api_workflow__workflow_id__states__state_link_id__set_initial_put: {
        parameters: {
            query?: never;
            header?: {
                "X-Workspace-ID"?: string | null;
                authorization?: string | null;
            };
            path: {
                workflow_id: string;
                state_link_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    update_workflow_layout_api_workflow__workflow_id__layout_put: {
        parameters: {
            query?: never;
            header?: {
                "X-Workspace-ID"?: string | null;
                authorization?: string | null;
            };
            path: {
                workflow_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["WorkflowLayoutUpdate"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    add_transition_to_workflow_api_workflow__workflow_id__transitions_post: {
        parameters: {
            query?: never;
            header?: {
                "X-Workspace-ID"?: string | null;
                authorization?: string | null;
            };
            path: {
                workflow_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["TransitionInput"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    update_transition_api_workflow__workflow_id__transitions__transition_id__put: {
        parameters: {
            query?: never;
            header?: {
                "X-Workspace-ID"?: string | null;
                authorization?: string | null;
            };
            path: {
                workflow_id: string;
                transition_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["TransitionInput"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    remove_transition_from_workflow_api_workflow__workflow_id__transitions__transition_id__delete: {
        parameters: {
            query?: never;
            header?: {
                "X-Workspace-ID"?: string | null;
                authorization?: string | null;
            };
            path: {
                workflow_id: string;
                transition_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    update_transition_visual_config_api_workflow__workflow_id__transitions__transition_id__visual_config_put: {
        parameters: {
            query?: never;
            header?: {
                "X-Workspace-ID"?: string | null;
                authorization?: string | null;
            };
            path: {
                workflow_id: string;
                transition_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["VisualConfigUpdate"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    download_template_api_import_export__entity__template_get: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                entity: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    validate_import_api_import_export__entity__validate_post: {
        parameters: {
            query?: {
                mode?: string;
            };
            header?: {
                authorization?: string | null;
            };
            path: {
                entity: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "multipart/form-data": components["schemas"]["Body_validate_import_api_import_export__entity__validate_post"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    validate_import_sheets_api_import_export__entity__validate_sheets_post: {
        parameters: {
            query?: {
                mode?: string;
            };
            header?: {
                authorization?: string | null;
            };
            path: {
                entity: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["Body_validate_import_sheets_api_import_export__entity__validate_sheets_post"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    execute_import_api_import_export__entity__execute_post: {
        parameters: {
            query?: {
                mode?: string;
            };
            header?: {
                authorization?: string | null;
            };
            path: {
                entity: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "multipart/form-data": components["schemas"]["Body_execute_import_api_import_export__entity__execute_post"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    execute_import_sheets_api_import_export__entity__execute_sheets_post: {
        parameters: {
            query?: {
                mode?: string;
            };
            header?: {
                authorization?: string | null;
            };
            path: {
                entity: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["Body_execute_import_sheets_api_import_export__entity__execute_sheets_post"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    export_entity_api_import_export__entity__export_get: {
        parameters: {
            query?: {
                format?: string;
            };
            header?: {
                authorization?: string | null;
            };
            path: {
                entity: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    get_exportable_fields_api_import_export__entity__exportable_fields_get: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                entity: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    export_entity_custom_api_import_export__entity__export_custom_post: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                entity: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["CustomExportRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    get_user_metadata_api_admin_meta_user_get: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    list_users_api_admin_users_get: {
        parameters: {
            query?: {
                skip?: number;
                limit?: number | null;
                page?: number;
                page_size?: number;
                search?: string;
                role?: string[] | null;
                is_active?: boolean[] | null;
            };
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ApiEnvelope_UserListPage_"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    create_user_api_admin_users_post: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["UserCreate"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ApiEnvelope_UserRead_"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    update_user_api_admin_users__user_id__put: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                user_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["UserUpdate"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ApiEnvelope_UserRead_"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    delete_user_api_admin_users__user_id__delete: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                user_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    assign_role_to_user_api_admin_users__user_id__roles_post: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                user_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["UserRoleAssign"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ApiEnvelope_NoneType_"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    add_role_to_user_api_admin_users__user_id__roles__role_id__post: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                user_id: string;
                role_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    remove_role_from_user_api_admin_users__user_id__roles__role_id__delete: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                user_id: string;
                role_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    get_role_metadata_api_admin_meta_role_get: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    list_roles_api_admin_roles_get: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ApiEnvelope_List_RoleListItem__"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    create_role_api_admin_roles_post: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["RoleCreate"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ApiEnvelope_RoleRead_"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    update_role_api_admin_roles__role_id__put: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                role_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["RoleUpdate"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ApiEnvelope_RoleRead_"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    delete_role_api_admin_roles__role_id__delete: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                role_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    get_entities_by_module_api_admin_permissions_entities_get: {
        parameters: {
            query?: {
                page?: number;
                page_size?: number;
                search?: string | null;
            };
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    get_permission_matrix_api_admin_permissions_matrix_get: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    get_role_permissions_api_admin_permissions_role__role_id__get: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                role_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    update_role_permissions_api_admin_permissions_role__role_id__put: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                role_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": Record<string, never>;
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    set_permission_api_admin_permissions_set_post: {
        parameters: {
            query: {
                role_id: string;
                entity_name: string;
                can_read?: boolean;
                can_create?: boolean;
                can_update?: boolean;
                can_delete?: boolean;
                can_select?: boolean;
                can_export?: boolean;
                can_import?: boolean;
                in_sidebar?: boolean;
                row_scope?: string;
            };
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    set_user_permission_api_admin_users_permissions_set_post: {
        parameters: {
            query: {
                user_id: string;
                entity_name: string;
                can_read?: boolean;
                can_create?: boolean;
                can_update?: boolean;
                can_delete?: boolean;
                can_select?: boolean;
                can_export?: boolean;
                can_import?: boolean;
                in_sidebar?: boolean;
                row_scope?: string;
            };
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    update_module_order_api_admin_ordering_modules_put: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": Record<string, never>;
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    get_module_entities_api_admin_ordering_entities_get: {
        parameters: {
            query: {
                /** @description Module name to get entities for */
                module: string;
            };
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    update_entity_order_api_admin_ordering_entities_put: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": Record<string, never>;
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    admin_list_sessions_api_admin_admin_sessions_get: {
        parameters: {
            query?: {
                user_id?: string | null;
                active_only?: boolean;
                page?: number;
                page_size?: number;
            };
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    admin_my_sessions_api_admin_admin_sessions_me_get: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    admin_revoke_session_api_admin_admin_sessions__session_id__delete: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                session_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    admin_revoke_user_sessions_api_admin_admin_sessions_user__user_id__delete: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                user_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    admin_list_api_keys_api_admin_admin_api_keys_get: {
        parameters: {
            query?: {
                user_id?: string | null;
            };
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    admin_create_api_key_api_admin_admin_api_keys_post: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["APIKeyCreate"];
            };
        };
        responses: {
            /** @description Successful Response */
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    admin_revoke_api_key_api_admin_admin_api_keys__key_id__delete: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                key_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    get_profile_api_profile_get: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    update_profile_api_profile_put: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["ProfileUpdate"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    update_password_api_profile_password_put: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["PasswordUpdate"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    setup_status_api_setup_status_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
        };
    };
    create_admin_api_setup_create_admin_post: {
        parameters: {
            query?: never;
            header?: {
                "X-Setup-Token"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["SetupAdminRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    resolve_user_display_names_api_system_users_resolve_display_names_get: {
        parameters: {
            query: {
                /** @description Comma-separated list of user IDs to resolve */
                user_ids: string;
            };
            header?: {
                "X-Workspace-ID"?: string | null;
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    health_check_api_health_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
        };
    };
    health_db_api_health_db_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
        };
    };
    health_cache_api_health_cache_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
        };
    };
    version_info_api_version_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
        };
    };
    system_list_attachments_api_attachments__entity___record_id__get: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                entity: string;
                record_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    system_upload_attachment_api_attachments__entity___record_id__post: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                entity: string;
                record_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "multipart/form-data": components["schemas"]["Body_system_upload_attachment_api_attachments__entity___record_id__post"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    system_download_attachment_api_attachments__entity___record_id___attachment_id__download_get: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                entity: string;
                record_id: string;
                attachment_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    system_view_attachment_api_attachments__entity___record_id___attachment_id__view_get: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                entity: string;
                record_id: string;
                attachment_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    system_delete_attachment_api_attachments__entity___record_id___attachment_id__delete: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                entity: string;
                record_id: string;
                attachment_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    list_feature_flags_api_feature_flags_get: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    get_feature_flag_api_feature_flags__key__get: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                key: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    list_audit_log_api_audit_log_get: {
        parameters: {
            query?: {
                entity?: string | null;
                user_id?: string | null;
                action?: string | null;
                record_id?: string | null;
                date_from?: string | null;
                date_to?: string | null;
                page?: number;
                page_size?: number;
            };
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    get_audit_log_entry_api_audit_log__log_id__get: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                log_id: number;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    notification_catalog_api_notifications_catalog_get: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    my_notification_subscriptions_api_notifications_subscriptions_me_get: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    subscribe_notifications_api_notifications_subscriptions_me_post: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["SubscribeBody"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    unsubscribe_notifications_api_notifications_subscriptions_me__subscription_id__delete: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                subscription_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    send_test_email_api_email_send_test_post: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["Body_send_test_email_api_email_send_test_post"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    send_record_notification_api_email_notify_post: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["Body_send_record_notification_api_email_notify_post"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    send_custom_email_api_email_send_custom_post: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["Body_send_custom_email_api_email_send_custom_post"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    get_branding_settings_api_settings_branding_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
        };
    };
    update_branding_settings_api_settings_branding_put: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["BrandingSettingsUpdate"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    upload_branding_logo_api_settings_branding_logo_post: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "multipart/form-data": components["schemas"]["Body_upload_branding_logo_api_settings_branding_logo_post"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    delete_branding_logo_api_settings_branding_logo_delete: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    list_audit_logs_api_audit_ledger_audit_logs_get: {
        parameters: {
            query?: {
                reference_entity?: string | null;
                reference_id?: string | null;
                action?: string | null;
                actor_id?: string | null;
                date_from?: string | null;
                date_to?: string | null;
                page?: number;
                page_size?: number;
            };
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DataResponse_ItemsPage_AuditLogRead__"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    audit_log_report_api_audit_ledger_audit_logs_report_get: {
        parameters: {
            query?: {
                date_from?: string | null;
                date_to?: string | null;
                group_by?: string | null;
            };
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    list_ledger_api_audit_ledger_ledger_get: {
        parameters: {
            query?: {
                user_id?: string | null;
                entry_type?: string | null;
                reference_entity?: string | null;
                period_from?: string | null;
                period_to?: string | null;
                page?: number;
                page_size?: number;
            };
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DataResponse_ItemsPage_LedgerRead__"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    ledger_report_api_audit_ledger_ledger_report_get: {
        parameters: {
            query?: {
                user_id?: string | null;
                entry_type?: string | null;
                reference_entity?: string | null;
                period_from?: string | null;
                period_to?: string | null;
                group_by?: string | null;
            };
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    list_project_member_candidates_api_project_tasks_projects__project_id__member_candidates_get: {
        parameters: {
            query?: never;
            header?: {
                "X-Workspace-ID"?: string | null;
                authorization?: string | null;
            };
            path: {
                project_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    list_my_tasks_api_project_tasks_my_tasks_get: {
        parameters: {
            query?: {
                status?: string;
                project_id?: string | null;
                assignee_id?: string | null;
                assignee_ids?: string[] | null;
                state?: string | null;
                states?: string[] | null;
                search?: string | null;
                page?: number;
                page_size?: number;
            };
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["TaskListPage"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    list_tasks_api_project_tasks_tasks_get: {
        parameters: {
            query?: {
                project_id?: string | null;
                states?: string[] | null;
                search?: string | null;
                page?: number;
                page_size?: number;
            };
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["TaskListPage"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    create_task_api_project_tasks_tasks_post: {
        parameters: {
            query?: never;
            header?: {
                "X-Workspace-ID"?: string | null;
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["TaskCreate"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DataResponse_TaskRead_"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    list_projects_api_project_tasks_projects_get: {
        parameters: {
            query?: {
                page?: number;
                page_size?: number;
            };
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ListPage_ProjectListItem_"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    create_project_api_project_tasks_projects_post: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["ProjectCreate"];
            };
        };
        responses: {
            /** @description Successful Response */
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DataResponse_ProjectRead_"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    get_project_api_project_tasks_projects__project_id__get: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                project_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DataResponse_ProjectRead_"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    update_project_api_project_tasks_projects__project_id__patch: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                project_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["ProjectUpdate"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DataResponse_ProjectRead_"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    get_task_api_project_tasks_tasks__task_id__get: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                task_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DataResponse_TaskRead_"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    delete_task_api_project_tasks_tasks__task_id__delete: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                task_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            204: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    update_task_api_project_tasks_tasks__task_id__patch: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                task_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["TaskUpdate"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DataResponse_TaskRead_"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    assign_task_api_project_tasks_tasks__task_id__assign_post: {
        parameters: {
            query?: never;
            header?: {
                "X-Workspace-ID"?: string | null;
                authorization?: string | null;
            };
            path: {
                task_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["TaskAssignmentCreate"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DataResponse_TaskAssignmentRead_"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    list_task_assignments_api_project_tasks_tasks__task_id__assignments_get: {
        parameters: {
            query?: {
                page?: number;
                page_size?: number;
            };
            header?: {
                authorization?: string | null;
            };
            path: {
                task_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ListPage_TaskAssignmentRead_"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    list_task_submissions_api_project_tasks_tasks__task_id__submissions_get: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                task_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DataResponse_list_TaskSubmissionListItem__"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    get_task_deliverable_api_project_tasks_tasks__task_id__deliverable_get: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                task_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DataResponse_TaskSummaryRead_"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    create_submission_api_project_tasks_submissions_post: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["TaskSubmissionCreate"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DataResponse_TaskSubmissionRead_"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    approve_submission_api_project_tasks_submissions__submission_id__approve_post: {
        parameters: {
            query?: never;
            header?: {
                "X-Workspace-ID"?: string | null;
                authorization?: string | null;
            };
            path: {
                submission_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["TaskApprovalCreate"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DataResponse_TaskApprovalRead_"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    list_task_eligibility_api_project_tasks_eligibility_get: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    list_task_types_api_project_tasks_task_types_get: {
        parameters: {
            query?: {
                page?: number;
                page_size?: number;
            };
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ListPage_TaskTypeListItem_"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    create_task_type_api_project_tasks_task_types_post: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["TaskTypeCreate"];
            };
        };
        responses: {
            /** @description Successful Response */
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DataResponse_TaskTypeListItem_"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    update_task_type_api_project_tasks_task_types__task_type_id__patch: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                task_type_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["TaskTypeUpdate"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DataResponse_TaskTypeListItem_"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    list_task_categories_api_project_tasks_task_categories_get: {
        parameters: {
            query?: {
                page?: number;
                page_size?: number;
            };
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ListPage_TaskCategoryListItem_"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    create_task_category_api_project_tasks_task_categories_post: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["TaskCategoryCreate"];
            };
        };
        responses: {
            /** @description Successful Response */
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DataResponse_TaskCategoryListItem_"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    update_task_category_api_project_tasks_task_categories__category_id__patch: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                category_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["TaskCategoryUpdate"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DataResponse_TaskCategoryListItem_"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    list_project_members_api_project_tasks_projects__project_id__members_get: {
        parameters: {
            query?: {
                page?: number;
                page_size?: number;
            };
            header?: {
                authorization?: string | null;
            };
            path: {
                project_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ListPage_ProjectMemberListItem_"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    add_project_member_api_project_tasks_projects__project_id__members_post: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                project_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["ProjectMemberCreate"];
            };
        };
        responses: {
            /** @description Successful Response */
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DataResponse_ProjectMemberListItem_"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    remove_project_member_api_project_tasks_project_members__member_id__delete: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                member_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            204: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    update_project_member_api_project_tasks_project_members__member_id__patch: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                member_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["ProjectMemberUpdate"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DataResponse_ProjectMemberListItem_"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    list_task_links_api_project_tasks_tasks__task_id__links_get: {
        parameters: {
            query?: {
                page?: number;
                page_size?: number;
            };
            header?: {
                authorization?: string | null;
            };
            path: {
                task_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ListPage_TaskLinkListItem_"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    add_task_link_api_project_tasks_tasks__task_id__links_post: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                task_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["TaskLinkCreate"];
            };
        };
        responses: {
            /** @description Successful Response */
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    update_task_link_api_project_tasks_task_links__link_id__patch: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                link_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["TaskLinkUpdate"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    list_workspaces_api_workspaces_get: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DataEnvelope_List_WorkspaceListItem__"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    get_workspace_context_api_workspaces_context_get: {
        parameters: {
            query?: never;
            header?: {
                "X-Workspace-ID"?: string | null;
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DataEnvelope_WorkspaceContextRead_"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    select_workspace_context_api_workspaces_context_post: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["WorkspaceContextRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DataEnvelope_WorkspaceContextRead_"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    list_project_user_directory_api_workspaces_directory_get: {
        parameters: {
            query?: {
                search?: string | null;
                project_id?: string | null;
                page?: number;
                page_size?: number | null;
            };
            header?: {
                "X-Workspace-ID"?: string | null;
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PagedEnvelope_DirectoryUserRead_"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    list_hr_user_directory_api_workspaces_hr_directory_get: {
        parameters: {
            query?: {
                page?: number;
                page_size?: number;
                search?: string | null;
            };
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PagedEnvelope_DirectoryUserRead_"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    update_workspace_api_workspaces__workspace_id__patch: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                workspace_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["WorkspaceUpdate"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DataEnvelope_WorkspaceRead_"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    list_workspace_teams_api_workspaces__workspace_id__teams_get: {
        parameters: {
            query?: never;
            header?: {
                "X-Workspace-ID"?: string | null;
                authorization?: string | null;
            };
            path: {
                workspace_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DataEnvelope_List_WorkspaceTeamRead__"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    create_workspace_team_api_workspaces__workspace_id__teams_post: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                workspace_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["WorkspaceTeamCreate"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DataEnvelope_WorkspaceTeamRead_"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    list_workspace_memberships_api_workspaces__workspace_id__memberships_get: {
        parameters: {
            query?: never;
            header?: {
                "X-Workspace-ID"?: string | null;
                authorization?: string | null;
            };
            path: {
                workspace_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DataEnvelope_List_WorkspaceMembershipRead__"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    assign_workspace_membership_api_workspaces__workspace_id__memberships_post: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                workspace_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["MembershipRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DataEnvelope_WorkspaceMembershipRead_"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    remove_workspace_membership_api_workspaces__workspace_id__memberships__membership_id__delete: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                workspace_id: string;
                membership_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ApiEnvelope_NoneType_"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    list_departments_api_departments_get: {
        parameters: {
            query?: {
                page?: number;
                page_size?: number;
            };
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ListPage_DepartmentListItem_"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    create_department_api_departments_post: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["DepartmentCreate"];
            };
        };
        responses: {
            /** @description Successful Response */
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DataResponse_DepartmentListItem_"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    update_department_api_departments__department_id__patch: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                department_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["DepartmentUpdate"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DataResponse_DepartmentListItem_"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    cancel_planner_event_api_planner_events__event_id__delete: {
        parameters: {
            query?: never;
            header?: {
                "X-Workspace-ID"?: string | null;
                authorization?: string | null;
            };
            path: {
                event_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    update_planner_event_api_planner_events__event_id__patch: {
        parameters: {
            query?: never;
            header?: {
                "X-Workspace-ID"?: string | null;
                authorization?: string | null;
            };
            path: {
                event_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["PlannerEventUpdate"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    list_planner_activities_api_planner_activities_get: {
        parameters: {
            query: {
                start: string;
                end: string;
                page?: number;
                page_size?: number;
                project_id?: string | null;
                team_id?: string | null;
                workspace_id?: string | null;
            };
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    create_planner_event_api_planner_events_post: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["PlannerEventCreate"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    list_foreign_schedule_summary_api_planner_activities_summary_get: {
        parameters: {
            query: {
                start: string;
                end: string;
                page?: number;
                page_size?: number;
                workspace_id?: string | null;
            };
            header?: {
                "X-Workspace-ID"?: string | null;
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    create_schedule_series_api_planner_series_post: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["ScheduleSeriesCreate"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    list_workspace_resources_api_planner_resources_get: {
        parameters: {
            query?: {
                workspace_id?: string | null;
            };
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    create_workspace_resource_api_planner_resources_post: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["WorkspaceResourceCreate"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    update_workspace_resource_api_planner_resources__resource_id__patch: {
        parameters: {
            query?: never;
            header?: {
                "X-Workspace-ID"?: string | null;
                authorization?: string | null;
            };
            path: {
                resource_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["WorkspaceResourceUpdate"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    create_resource_booking_api_planner_bookings_post: {
        parameters: {
            query?: never;
            header?: {
                "X-Workspace-ID"?: string | null;
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["ResourceBookingCreate"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    update_schedule_occurrence_api_planner_occurrences__occurrence_id__patch: {
        parameters: {
            query?: never;
            header?: {
                "X-Workspace-ID"?: string | null;
                authorization?: string | null;
            };
            path: {
                occurrence_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["OccurrenceUpdate"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    cancel_resource_booking_api_planner_bookings__booking_id__delete: {
        parameters: {
            query?: never;
            header?: {
                "X-Workspace-ID"?: string | null;
                authorization?: string | null;
            };
            path: {
                booking_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    list_payroll_task_types_api_payroll_task_types_get: {
        parameters: {
            query?: {
                search?: string | null;
                page?: number;
                page_size?: number;
            };
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    list_employee_rates_api_payroll_rates_get: {
        parameters: {
            query?: {
                workspace_id?: string[] | null;
                user_id?: string | null;
                task_type_id?: string | null;
                search?: string | null;
                page?: number;
                page_size?: number;
            };
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    create_employee_rate_api_payroll_rates_post: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["EmployeeRateRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    employee_rate_options_api_payroll_rate_options_get: {
        parameters: {
            query?: {
                workspace_id?: string | null;
            };
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    update_employee_rate_api_payroll_rates__rate_id__put: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                rate_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["EmployeeRateRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    delete_employee_rate_api_payroll_rates__rate_id__delete: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                rate_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    get_hr_payroll_summary_api_payroll_hr_summary_get: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    get_hr_payroll_periods_overview_api_payroll_hr_periods_overview_get: {
        parameters: {
            query?: {
                page?: number;
                page_size?: number;
                status?: string[] | null;
                period_month?: string | null;
                search?: string | null;
            };
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    list_hr_payroll_tasks_api_payroll_hr_tasks_get: {
        parameters: {
            query?: {
                page?: number;
                page_size?: number;
            };
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    get_employee_rate_breakdown_api_payroll_hr_users__user_id__rates_get: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                user_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    list_payroll_periods_api_payroll_periods_get: {
        parameters: {
            query?: {
                page?: number | null;
                page_size?: number;
            };
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PagedEnvelope_PayrollPeriodRead_"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    create_payroll_period_api_payroll_periods_post: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["CreatePayrollPeriodRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PayrollPeriodActionResponse"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    get_payroll_settings_api_payroll_settings_get: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DataEnvelope_PayrollSettingsRead_"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    update_payroll_settings_api_payroll_settings_put: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["PayrollSettingsUpdate"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PayrollSettingsSaved"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    get_payroll_period_api_payroll_periods__period_id__get: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                period_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DataEnvelope_PayrollPeriodRead_"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    preview_payroll_api_payroll_periods__period_id__preview_get: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                period_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    list_payroll_period_entries_api_payroll_periods__period_id__entries_get: {
        parameters: {
            query?: {
                page?: number;
                page_size?: number;
            };
            header?: {
                authorization?: string | null;
            };
            path: {
                period_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    get_payroll_period_entry_api_payroll_periods__period_id__entries__entry_id__get: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                period_id: string;
                entry_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    list_payroll_entry_line_items_api_payroll_entries__payroll_entry_id__line_items_get: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                payroll_entry_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    generate_payroll_api_payroll_periods_generate_post: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["GeneratePayrollRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PayrollGenerateActionResponse"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    approve_payroll_period_api_payroll_periods__period_id__approve_post: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                period_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PayrollPeriodActionResponse"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    list_my_payroll_invoices_api_payroll_my_invoices_get: {
        parameters: {
            query?: {
                page?: number;
                page_size?: number;
            };
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    approve_payroll_entry_api_payroll_entries__payroll_entry_id__approve_post: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                payroll_entry_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    adjust_payroll_entry_rates_api_payroll_entries__payroll_entry_id__rates_put: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                payroll_entry_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["AdjustPayrollRatesRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    pay_payroll_entry_api_payroll_entries__payroll_entry_id__pay_post: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                payroll_entry_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    payroll_period_attendance_employees: {
        parameters: {
            query?: {
                page?: number;
                page_size?: number;
            };
            header?: {
                authorization?: string | null;
            };
            path: {
                payroll_period_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    payroll_employee_period_attendance: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                payroll_period_id: string;
                user_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    payroll_approve_employee_period_attendance: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                payroll_period_id: string;
                user_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["AttendancePeriodApprovalWrite"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    payroll_review_attendance_correction: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                correction_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["AttendanceReviewWrite"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    list_my_payslips_api_payroll_my_payslips_get: {
        parameters: {
            query?: {
                page?: number;
                page_size?: number;
            };
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ListPage_PayslipListItem_"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    lock_period_api_payroll_periods__period_id__lock_post: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                period_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DataOnly_PayrollRunLockBody_"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    list_runs_api_payroll_periods__period_id__runs_get: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                period_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DataOnly_list_PayrollRunSummary__"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    get_run_api_payroll_runs__run_id__get: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                run_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DataOnly_PayrollRunDetail_"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    get_dtr_api_payroll_runs__run_id__dtr_get: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                run_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DataOnly_DtrBody_"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    add_adjustment_api_payroll_runs__run_id__dtr_adjustments_post: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                run_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["AdjustmentIn"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DataOnly_DtrAdjustmentRead_"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    approve_dtr_api_payroll_runs__run_id__dtr_approve_post: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                run_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["DtrApprovalIn"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["StatusOnly"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    get_tasks_api_payroll_runs__run_id__tasks_get: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                run_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DataOnly_list_RunTaskRow__"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    set_tasks_api_payroll_runs__run_id__tasks_put: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                run_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["TasksIn"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["StatusOnly"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    get_final_api_payroll_runs__run_id__final_get: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                run_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DataOnly_FinalBody_"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    add_override_api_payroll_runs__run_id__lines_post: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                run_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["OverrideIn"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DataOnly_PayrollRunLineRead_"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    update_override_api_payroll_runs__run_id__lines__line_id__put: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                run_id: string;
                line_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["OverrideUpdateIn"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DataOnly_PayrollRunLineRead_"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    approve_run_api_payroll_runs__run_id__approve_post: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                run_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DataOnly_PayslipRead_"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    carry_over_api_payroll_runs__run_id__tasks_carry_over_post: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                run_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["CarryOverIn"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["StatusOnly"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    mark_paid_api_payroll_periods__period_id__mark_paid_post: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                period_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DataOnly_PayrollPeriodRead_"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    update_employee_profile_api_payroll_employees__employee_id__profile_put: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                employee_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["EmployeeProfileIn"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DataOnly_PayProfile_"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    list_employee_pay_profiles_api_payroll_employees_get: {
        parameters: {
            query?: {
                search?: string | null;
                page?: number;
                page_size?: number;
            };
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ListPage_PayProfileListItem_"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    get_today_api_attendance_today_get: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DataEnvelope_AttendanceTodayRead_"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    list_mine_api_attendance_mine_get: {
        parameters: {
            query?: {
                page?: number;
                page_size?: number;
            };
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ListPage_AttendanceRecordRead_"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    request_correction_api_attendance__record_id__correction_requests_post: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                record_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["AttendanceCorrectionWrite"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DataEnvelope_AttendanceCorrectionRead_"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    list_my_corrections_api_attendance_correction_requests_mine_get: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DataEnvelope_list_AttendanceCorrectionRead__"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    list_pending_corrections_api_attendance_hr_corrections_pending_get: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DataEnvelope_list_AttendanceCorrectionRead__"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    review_correction_api_attendance_hr_corrections__correction_id__decision_post: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                correction_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["AttendanceReviewWrite"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DataEnvelope_AttendanceCorrectionRead_"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    list_period_attendance_employees_api_attendance_hr_payroll_periods__payroll_period_id__employees_get: {
        parameters: {
            query?: {
                page?: number;
                page_size?: number;
            };
            header?: {
                authorization?: string | null;
            };
            path: {
                payroll_period_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ListPage_AttendanceEmployeeGroupRead_"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    list_employee_period_attendance_api_attendance_hr_payroll_periods__payroll_period_id__employees__user_id__records_get: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                payroll_period_id: string;
                user_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DataEnvelope_list_AttendanceRecordWithCorrection__"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    approve_employee_period_attendance_api_attendance_hr_payroll_periods__payroll_period_id__employees__user_id__approve_post: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                payroll_period_id: string;
                user_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["AttendancePeriodApprovalWrite"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DataEnvelope_AttendancePeriodApprovalResult_"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    time_in_api_attendance_time_in_post: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DataEnvelope_AttendanceRecordRead_"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    time_out_api_attendance_time_out_post: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DataEnvelope_AttendanceRecordRead_"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    list_pending_api_attendance_hr_pending_get: {
        parameters: {
            query?: {
                page?: number;
                page_size?: number;
            };
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ListPage_AttendanceRecordRead_"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    review_record_api_attendance_hr__record_id__decision_post: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                record_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["AttendanceReviewWrite"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DataEnvelope_AttendanceRecordRead_"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    list_short_links_api_utils_links_get: {
        parameters: {
            query?: {
                status?: string;
                search?: string | null;
                page?: number;
                page_size?: number;
            };
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    create_short_link_api_utils_links_post: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": Record<string, never>;
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    get_short_link_api_utils_links__link_id__get: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                link_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    update_short_link_api_utils_links__link_id__patch: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                link_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": Record<string, never>;
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    redirect_short_link_api_utils_go__slug__get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                slug: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    generate_qr_api_utils_qr_generate_post: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": Record<string, never>;
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    list_qr_codes_api_utils_qr_get: {
        parameters: {
            query?: {
                page?: number;
                page_size?: number;
            };
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    get_qr_code_api_utils_qr__qr_id__get: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                qr_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    download_qr_api_utils_qr__qr_id__download_get: {
        parameters: {
            query?: {
                format?: string | null;
            };
            header?: {
                authorization?: string | null;
            };
            path: {
                qr_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    get_artist_feed_api_integrations_bahandi_v1_artists__artist_id__feed_get: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                artist_id: number;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    create_feed_credential_api_integrations_bahandi_v1_credentials__artist_id__post: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                artist_id: number;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    delete_feed_credential_api_integrations_bahandi_v1_credentials__artist_id__delete: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                artist_id: number;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            204: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    run_press_outbox_api_integrations_bahandi_v1_press_outbox_process_post: {
        parameters: {
            query?: never;
            header?: {
                "X-Bahandi-Worker-Token"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    list_press_outbox_api_integrations_bahandi_v1_press_outbox_get: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    retry_press_outbox_api_integrations_bahandi_v1_press_outbox__outbox_id__retry_post: {
        parameters: {
            query?: never;
            header?: {
                "X-Bahandi-Worker-Token"?: string | null;
            };
            path: {
                outbox_id: number;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    list_items_api_inventory_items_get: {
        parameters: {
            query?: {
                active_only?: boolean;
            };
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DataResponse_list_ItemRead__"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    create_item_api_inventory_items_post: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["ItemWrite"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DataResponse_ItemRead_"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    list_reorder_alerts_api_inventory_items_reorder_alerts_get: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DataResponse_list_ItemRead__"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    update_item_api_inventory_items__item_id__put: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                item_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["ItemWrite"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DataResponse_ItemRead_"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    opening_balance_api_inventory_items__item_id__opening_balance_post: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                item_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["OpeningBalanceWrite"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DataResponse_ItemRead_"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    list_groups_api_inventory_groups_get: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DataResponse_list_ItemGroupRead__"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    create_group_api_inventory_groups_post: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["ItemGroupWrite"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DataResponse_ItemGroupRead_"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    update_group_api_inventory_groups__group_id__put: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                group_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["ItemGroupWrite"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DataResponse_ItemGroupRead_"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    list_requests_api_inventory_purchase_requests_get: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DataResponse_list_PurchaseRequestRead__"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    create_request_api_inventory_purchase_requests_post: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["PurchaseRequestWrite"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DataResponse_PurchaseRequestRead_"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    get_request_api_inventory_purchase_requests__request_id__get: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                request_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DataResponse_PurchaseRequestRead_"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    update_request_api_inventory_purchase_requests__request_id__put: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                request_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["PurchaseRequestWrite"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DataResponse_PurchaseRequestRead_"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    request_action_api_inventory_purchase_requests__request_id__action_post: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                request_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["WorkflowActionWrite"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DataResponse_PurchaseRequestRead_"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    list_receipts_api_inventory_receipts_get: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DataResponse_list_PurchaseReceiptRead__"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    create_receipt_api_inventory_receipts_post: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["PurchaseReceiptWrite"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DataResponse_PurchaseReceiptRead_"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    get_receipt_api_inventory_receipts__receipt_id__get: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                receipt_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DataResponse_PurchaseReceiptRead_"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    update_receipt_api_inventory_receipts__receipt_id__put: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                receipt_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["PurchaseReceiptWrite"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DataResponse_PurchaseReceiptRead_"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    receipt_action_api_inventory_receipts__receipt_id__action_post: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                receipt_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["WorkflowActionWrite"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DataResponse_PurchaseReceiptRead_"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    assistant_status_api_features_assistant_status_get: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    assistant_usage_api_features_assistant_usage_get: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["AssistantUsageResponse"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    list_assistant_conversations_api_features_assistant_conversations_get: {
        parameters: {
            query?: {
                page?: number;
                page_size?: number;
            };
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["AssistantConversationListResponse"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    get_assistant_conversation_api_features_assistant_conversations__conversation_id__get: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                conversation_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["AssistantConversationResponse"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    assistant_chat_api_features_assistant_chat_post: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
                "X-Workspace-ID"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["AssistantChatRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["AssistantChatResponse"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    global_search_api_features_search_get: {
        parameters: {
            query: {
                /** @description Search query */
                q: string;
                /** @description Limit search to a specific entity */
                entity?: string | null;
                page?: number;
                page_size?: number;
            };
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    list_comments_api_features_comments__entity___record_id__get: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                entity: string;
                record_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    add_comment_api_features_comments__entity___record_id__post: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                entity: string;
                record_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["CommentCreate"];
            };
        };
        responses: {
            /** @description Successful Response */
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    edit_comment_api_features_comments__entity___record_id___comment_id__put: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                entity: string;
                record_id: string;
                comment_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["CommentUpdate"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    delete_comment_api_features_comments__entity___record_id___comment_id__delete: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                entity: string;
                record_id: string;
                comment_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    list_favorites_api_features_favorites_get: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    add_favorite_api_features_favorites_post: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["FavoriteCreate"];
            };
        };
        responses: {
            /** @description Successful Response */
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    list_favorites_by_entity_api_features_favorites__entity__get: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                entity: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    remove_favorite_api_features_favorites__favorite_id__delete: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                favorite_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    list_tags_api_features_tags_get: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    create_tag_api_features_tags_post: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["TagCreate"];
            };
        };
        responses: {
            /** @description Successful Response */
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    delete_tag_api_features_tags__tag_id__delete: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                tag_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    apply_tag_api_features_tags__tag_id__apply__entity___record_id__post: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                tag_id: string;
                entity: string;
                record_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    remove_tag_api_features_tags__tag_id__apply__entity___record_id__delete: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                tag_id: string;
                entity: string;
                record_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    get_record_tags_api_features_tags_on__entity___record_id__get: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                entity: string;
                record_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    get_timeline_api_features_timeline__entity___record_id__get: {
        parameters: {
            query?: {
                page?: number;
                page_size?: number;
            };
            header?: {
                authorization?: string | null;
            };
            path: {
                entity: string;
                record_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    track_activity_api_features_user_activity_track_post: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["Body_track_activity_api_features_user_activity_track_post"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    track_activities_batch_api_features_user_activity_batch_post: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": Record<string, never>;
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    get_frequent_entities_api_features_user_activity_frequent_entities_get: {
        parameters: {
            query?: {
                limit?: number;
                days_ago?: number;
            };
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    get_frequent_pages_api_features_user_activity_frequent_pages_get: {
        parameters: {
            query?: {
                limit?: number;
                days_ago?: number;
            };
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    get_all_activities_api_features_user_activity_all_activities_get: {
        parameters: {
            query?: {
                activity_type?: string | null;
                limit?: number;
                days_ago?: number | null;
            };
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    get_recent_records_api_features_user_activity_recent_records_get: {
        parameters: {
            query?: {
                limit?: number;
            };
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    get_home_data_api_features_user_activity_home_data_get: {
        parameters: {
            query?: {
                entities_limit?: number;
                pages_limit?: number;
                records_limit?: number;
                days_ago?: number;
            };
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    get_dashboard_settings_api_features_user_settings_dashboard_get: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    update_dashboard_preferences_api_features_user_settings_dashboard_preferences_put: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["DashboardPreferencesUpdate"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    update_theme_api_features_user_settings_theme_put: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["ThemeUpdate"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    get_dashboard_options_api_features_user_settings_dashboard_options_get: {
        parameters: {
            query: {
                /** @description Dashboard key (e.g., work-management, procurement) */
                dashboard_key: string;
            };
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    root__get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
        };
    };
    health_health_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
        };
    };
}
