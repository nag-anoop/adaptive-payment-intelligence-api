Feature: Adaptive Payment Intelligence API functional behavior
  The API should provide consistent recommendation-only behavior for partner integrations.

  Scenario: Health endpoint reports service status
    When I request the API health endpoint
    Then the response status code should be 200
    And the health payload should report ok

  Scenario: Mandate risk scoring returns a decision payload
    Given consent validation passes
    And risk and recommendation engines return deterministic outputs
    And audit and risk repositories accept persistence
    When I submit a valid mandate risk request
    Then the response status code should be 200
    And the mandate risk response should include decision details

  Scenario: Mandate risk scoring fails when consent is invalid
    Given consent validation fails with missing consent
    When I submit a valid mandate risk request
    Then the response status code should be 400
    And the error code should be "CONSENT_VALIDATION_ERROR"

  Scenario: Recommendation request fails when decision does not exist
    Given no risk decision exists for recommendation lookup
    When I request recommendation for a missing decision
    Then the response status code should be 422
    And the error code should be "VALIDATION_ERROR"

  Scenario: Audit endpoint returns decision trail
    Given audit repository has decision events
    When I request audit trail for decision "DECISION_FUNC_005"
    Then the response status code should be 200
    And the audit response should include 2 events

  Scenario: Handoff creation returns pending handoff details
    Given handoff service returns a pending handoff
    When I create a handoff request
    Then the response status code should be 200
    And the handoff response should include id "HANDOFF_FUNC_001"

  Scenario: Tenant create and fetch return tenant profile
    Given tenant service can create and fetch a tenant
    When I create tenant "BANK_001" and fetch it
    Then the create tenant response status should be 200
    And the fetch tenant response status should be 200
    And both tenant responses should include partner id "BANK_001"
