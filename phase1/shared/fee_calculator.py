"""
Transfer fee calculation logic based on tiered fee structure
"""


class FeeCalculator:
    """
    Calculates transfer fees based on tiered structure with per-transfer caps.
    
    Fee Tiers:
    - $0 - $2,000.00: 0% (Free tier)
    - $2,000.01 - $10,000.00: 0.25% (cap: $20.00)
    - $10,000.01 - $20,000.00: 0.20% (cap: $25.00)
    - $20,000.01 - $50,000.00: 0.125% (cap: $40.00)
    - $50,000.01 - $100,000.00: 0.08% (cap: $50.00)
    - $100,000.01 and above: 0.05% (cap: $100.00)
    """
    
    # Define fee tiers: (min_amount, max_amount, percentage, cap)
    FEE_TIERS = [
        (0.00, 2000.00, 0.0000, None),           # Free tier
        (2000.00, 10000.00, 0.0025, 20.00),      # Entry tier: 0.25%
        (10000.00, 20000.00, 0.0020, 25.00),     # Mid tier: 0.20%
        (20000.00, 50000.00, 0.00125, 40.00),    # Upper-mid tier: 0.125%
        (50000.00, 100000.00, 0.0008, 50.00),    # High tier: 0.08%
        (100000.00, float('inf'), 0.0005, 100.00) # Top tier: 0.05%
    ]
    
    @staticmethod
    def calculate_fee(amount: float) -> float:
        """
        Calculate the transfer fee for a given amount.
        
        Args:
            amount: The transfer amount
            
        Returns:
            The calculated fee, rounded to 2 decimal places
            
        Raises:
            ValueError: If amount is negative or zero
        """
        if amount <= 0:
            raise ValueError("Transfer amount must be positive")
        
        # Find the appropriate tier
        for min_amt, max_amt, percentage, cap in FeeCalculator.FEE_TIERS:
            if min_amt < amount <= max_amt:
                # Calculate fee based on percentage
                fee = amount * percentage
                
                # Apply cap if exists
                if cap is not None and fee > cap:
                    fee = cap
                
                # Round to 2 decimal places
                return round(fee, 2)
        
        # Should never reach here given the infinity in the last tier
        raise ValueError(f"Invalid transfer amount: {amount}")
    
    @staticmethod
    def get_tier_info(amount: float) -> dict:
        """
        Get detailed information about the fee tier for a given amount.
        
        Args:
            amount: The transfer amount
            
        Returns:
            Dictionary with tier information including range, percentage, cap, and calculated fee
        """
        for min_amt, max_amt, percentage, cap in FeeCalculator.FEE_TIERS:
            if min_amt < amount <= max_amt:
                fee = FeeCalculator.calculate_fee(amount)
                return {
                    'amount': amount,
                    'tier_min': min_amt,
                    'tier_max': max_amt if max_amt != float('inf') else 'unlimited',
                    'percentage': percentage * 100,  # Convert to percentage
                    'cap': cap,
                    'calculated_fee': fee
                }
        
        raise ValueError(f"Invalid transfer amount: {amount}")


def test_fee_calculator():
    """Test function to verify fee calculation across all tiers"""
    test_cases = [
        # (amount, expected_fee, description)
        (1000.00, 0.00, "Free tier"),
        (2000.00, 0.00, "Free tier boundary"),
        (2000.01, 5.00, "Entry tier start"),
        (5000.00, 12.50, "Entry tier middle"),
        (8000.00, 20.00, "Entry tier capped"),
        (10000.00, 20.00, "Entry tier boundary capped"),
        (10000.01, 20.00, "Mid tier start"),
        (15000.00, 25.00, "Mid tier capped"),
        (20000.00, 25.00, "Mid tier boundary capped"),
        (30000.00, 37.50, "Upper-mid tier"),
        (50000.00, 40.00, "Upper-mid tier boundary capped"),
        (75000.00, 50.00, "High tier capped"),
        (100000.00, 50.00, "High tier boundary capped"),
        (150000.00, 75.00, "Top tier"),
        (200000.00, 100.00, "Top tier capped"),
    ]
    
    print("=== Fee Calculator Test Cases ===\n")
    all_passed = True
    
    for amount, expected_fee, description in test_cases:
        calculated_fee = FeeCalculator.calculate_fee(amount)
        passed = abs(calculated_fee - expected_fee) < 0.01  # Allow small floating point difference
        status = "✓ PASS" if passed else "✗ FAIL"
        
        if not passed:
            all_passed = False
        
        print(f"{status} | ${amount:>12,.2f} | Fee: ${calculated_fee:>6.2f} (expected: ${expected_fee:>6.2f}) | {description}")
    
    print(f"\n{'All tests passed!' if all_passed else 'Some tests failed!'}")
    return all_passed


if __name__ == "__main__":
    test_fee_calculator()
