"""
Complete Orthogonalization Example for Trading Strategies
==========================================================

This module demonstrates how to use orthogonalization to remove unwanted 
risk factors and create pure alpha signals in quantitative trading.

Methods covered:
1. Residualization (simplest, most practical)
2. Gram-Schmidt orthogonalization (ordered factors)
3. PCA-based orthogonalization (most robust)
4. Verification and validation

Use cases:
- Remove market beta from equity signals
- Remove sector exposure from stock picks
- Remove macro factors from commodity trades
- Create market-neutral strategies
"""

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from sklearn.linear_model import LinearRegression
from sklearn.preprocessing import StandardScaler
from sklearn.decomposition import PCA
import statsmodels.api as sm
from scipy.stats import pearsonr, spearmanr
import warnings
warnings.filterwarnings('ignore')


# ============================================================================
# METHOD 1: RESIDUALIZATION (SIMPLEST & MOST PRACTICAL)
# ============================================================================

class ResidualOrthogonalization:
    """
    Remove unwanted factors from a signal using regression residuals.
    
    This is the simplest and most interpretable approach. You regress
    your signal on unwanted factors and keep only the residuals.
    """
    
    def __init__(self, signal, unwanted_factors):
        """
        Parameters:
        -----------
        signal : pd.Series or np.array
            Your alpha signal (returns, momentum, etc.)
        unwanted_factors : pd.DataFrame or np.array
            Factors you want to remove (market returns, sector exposure, etc.)
        """
        self.signal = np.asarray(signal).flatten()
        self.unwanted_factors = np.asarray(unwanted_factors)
        self.model = None
        self.orthogonal_signal = None
        self.factor_names = None
        
    def fit(self):
        """Fit regression model to extract residuals."""
        # Ensure factors are 2D
        if self.unwanted_factors.ndim == 1:
            X = self.unwanted_factors.reshape(-1, 1)
        else:
            X = self.unwanted_factors
        
        # Fit OLS regression
        self.model = LinearRegression()
        self.model.fit(X, self.signal)
        
        # Extract residuals (the orthogonal signal)
        predictions = self.model.predict(X)
        self.orthogonal_signal = self.signal - predictions
        
        return self
    
    def get_orthogonal_signal(self):
        """Return the orthogonalized signal."""
        if self.orthogonal_signal is None:
            self.fit()
        return self.orthogonal_signal
    
    def get_factor_betas(self):
        """Return the factor loadings (betas)."""
        return self.model.coef_
    
    def get_alpha(self):
        """Return the intercept (alpha)."""
        return self.model.intercept_
    
    def get_r_squared(self):
        """Return R-squared (variance explained by factors)."""
        X = self.unwanted_factors.reshape(-1, 1) if self.unwanted_factors.ndim == 1 else self.unwanted_factors
        ss_res = np.sum((self.signal - self.model.predict(X)) ** 2)
        ss_tot = np.sum((self.signal - np.mean(self.signal)) ** 2)
        return 1 - (ss_res / ss_tot)
    
    def verify_orthogonality(self, unwanted_factors_names=None):
        """
        Verify that orthogonal signal is uncorrelated with factors.
        
        All correlations should be ~0 if orthogonalization worked.
        """
        if unwanted_factors_names is None:
            unwanted_factors_names = [f"Factor_{i}" for i in range(self.unwanted_factors.shape[1])]
        
        print("=" * 70)
        print("ORTHOGONALITY VERIFICATION")
        print("=" * 70)
        print(f"{'Factor':<20} {'Correlation':<15} {'p-value':<15} {'Status':<10}")
        print("-" * 70)
        
        for i, name in enumerate(unwanted_factors_names):
            factor_col = self.unwanted_factors[:, i] if self.unwanted_factors.ndim > 1 else self.unwanted_factors
            corr, pval = pearsonr(self.orthogonal_signal, factor_col)
            status = "✓ Good" if abs(corr) < 0.05 else "✗ Poor"
            print(f"{name:<20} {corr:<15.6f} {pval:<15.6f} {status:<10}")
        
        print("=" * 70)
        print(f"Variance explained by factors (R²): {self.get_r_squared():.4f}")
        print(f"Variance retained in orthogonal signal: {1 - self.get_r_squared():.4f}")
        print("=" * 70)


# ============================================================================
# METHOD 2: GRAM-SCHMIDT ORTHOGONALIZATION (ORDERED)
# ============================================================================

class GramSchmidtOrthogonalization:
    """
    Orthogonalize factors sequentially using Gram-Schmidt process.
    
    This allows you to control the order in which factors are orthogonalized.
    For example: remove market beta first, then size, then value.
    """
    
    def __init__(self, signal, unwanted_factors):
        self.signal = np.asarray(signal).flatten()
        self.unwanted_factors = np.asarray(unwanted_factors)
        self.orthogonal_signal = None
        
    def gram_schmidt(self):
        """
        Apply Gram-Schmidt orthogonalization sequentially.
        
        At each step, we:
        1. Regress signal on current factor
        2. Extract residuals
        3. Use residuals as input for next iteration
        """
        remaining_signal = self.signal.copy()
        
        # Process each factor sequentially
        for i in range(self.unwanted_factors.shape[1]):
            factor = self.unwanted_factors[:, i]
            
            # Regress remaining signal on current factor
            X = factor.reshape(-1, 1)
            model = LinearRegression()
            model.fit(X, remaining_signal)
            
            # Update signal to residuals
            remaining_signal = remaining_signal - model.predict(X)
        
        self.orthogonal_signal = remaining_signal
        return self
    
    def get_orthogonal_signal(self):
        """Return the orthogonalized signal."""
        if self.orthogonal_signal is None:
            self.gram_schmidt()
        return self.orthogonal_signal


# ============================================================================
# METHOD 3: PCA-BASED ORTHOGONALIZATION (MOST ROBUST)
# ============================================================================

class PCAOrthogonalization:
    """
    Use PCA to create an orthogonal signal space.
    
    This is more robust when factors are highly correlated.
    It identifies the main directions of variation in the factors
    and removes those from the signal.
    """
    
    def __init__(self, signal, unwanted_factors, n_components=None):
        self.signal = np.asarray(signal).flatten()
        self.unwanted_factors = np.asarray(unwanted_factors)
        self.n_components = n_components
        self.pca = None
        self.orthogonal_signal = None
        self.scaler = StandardScaler()
        
    def fit(self):
        """Fit PCA on factors and remove their variance from signal."""
        # Standardize factors
        X_scaled = self.scaler.fit_transform(self.unwanted_factors)
        
        # Determine number of components
        if self.n_components is None:
            self.n_components = min(self.unwanted_factors.shape[1], 
                                   int(0.95 * self.unwanted_factors.shape[1]))
        
        # Fit PCA
        self.pca = PCA(n_components=self.n_components)
        factor_components = self.pca.fit_transform(X_scaled)
        
        # Regress signal on PCA components
        model = LinearRegression()
        model.fit(factor_components, self.signal)
        
        # Extract residuals
        predictions = model.predict(factor_components)
        self.orthogonal_signal = self.signal - predictions
        
        return self
    
    def get_orthogonal_signal(self):
        """Return the orthogonalized signal."""
        if self.orthogonal_signal is None:
            self.fit()
        return self.orthogonal_signal
    
    def get_variance_explained(self):
        """Return cumulative variance explained by PCA components."""
        return np.sum(self.pca.explained_variance_ratio_)


# ============================================================================
# PRACTICAL EXAMPLE 1: EQUITY TRADING - REMOVE MARKET BETA
# ============================================================================

def example_equity_market_neutral():
    """
    Create a market-neutral equity signal by removing market beta.
    
    Scenario: We have a momentum-based stock selection signal,
    but it's contaminated by market beta. We want pure alpha.
    """
    print("\n" + "="*70)
    print("EXAMPLE 1: EQUITY TRADING - REMOVE MARKET BETA")
    print("="*70)
    
    # Generate synthetic data
    np.random.seed(42)
    n_periods = 252  # 1 year of daily data
    
    # Market returns (our unwanted factor)
    market_returns = np.random.normal(0.0005, 0.015, n_periods)
    
    # Our momentum signal (contaminated with market beta)
    # signal = 0.5 * market_returns + pure_alpha + noise
    pure_alpha = np.random.normal(0.0003, 0.010, n_periods)
    noise = np.random.normal(0, 0.008, n_periods)
    signal = 0.5 * market_returns + pure_alpha + noise
    
    # Apply residualization
    ortho = ResidualOrthogonalization(signal, market_returns)
    ortho.fit()
    orthogonal_signal = ortho.get_orthogonal_signal()
    
    # Results
    print(f"\nOriginal Signal Statistics:")
    print(f"  Mean return: {np.mean(signal):.6f}")
    print(f"  Sharpe ratio: {np.mean(signal) / np.std(signal) * np.sqrt(252):.4f}")
    print(f"  Correlation with market: {pearsonr(signal, market_returns)[0]:.4f}")
    
    print(f"\nOrthogonal Signal Statistics:")
    print(f"  Mean return: {np.mean(orthogonal_signal):.6f}")
    print(f"  Sharpe ratio: {np.mean(orthogonal_signal) / np.std(orthogonal_signal) * np.sqrt(252):.4f}")
    print(f"  Correlation with market: {pearsonr(orthogonal_signal, market_returns)[0]:.6f}")
    
    print(f"\nFactor Analysis:")
    print(f"  Beta to market: {ortho.get_factor_betas()[0]:.4f}")
    print(f"  Alpha (intercept): {ortho.get_alpha():.6f}")
    print(f"  R-squared: {ortho.get_r_squared():.4f}")
    
    # Verification
    ortho.verify_orthogonality(["Market Beta"])
    
    return signal, market_returns, orthogonal_signal


# ============================================================================
# PRACTICAL EXAMPLE 2: COMMODITY TRADING - REMOVE MACRO FACTORS
# ============================================================================

def example_commodity_remove_macro():
    """
    Create a commodity trading signal by removing macro factor exposure.
    
    Scenario: We have an oil trading signal based on technical analysis,
    but it contains exposure to macro factors (real rates, USD strength).
    We want pure commodity-specific alpha.
    """
    print("\n" + "="*70)
    print("EXAMPLE 2: COMMODITY TRADING - REMOVE MACRO FACTORS")
    print("="*70)
    
    np.random.seed(42)
    n_periods = 252
    
    # Macro factors
    real_rates = np.random.normal(0.001, 0.008, n_periods)
    dxy_strength = np.random.normal(0.0002, 0.010, n_periods)
    equity_beta = np.random.normal(0.0005, 0.012, n_periods)
    
    # Oil signal contaminated with macro exposure
    # signal = -0.3*real_rates + 0.4*dxy_strength + 0.2*equity_beta + pure_signal
    pure_oil_signal = np.random.normal(0.0004, 0.009, n_periods)
    noise = np.random.normal(0, 0.006, n_periods)
    signal = (-0.3*real_rates + 0.4*dxy_strength + 0.2*equity_beta + 
              pure_oil_signal + noise)
    
    # Stack factors
    macro_factors = np.column_stack([real_rates, dxy_strength, equity_beta])
    
    # Apply residualization
    ortho = ResidualOrthogonalization(signal, macro_factors)
    ortho.fit()
    orthogonal_signal = ortho.get_orthogonal_signal()
    
    # Results
    print(f"\nOriginal Signal Statistics:")
    print(f"  Mean return: {np.mean(signal):.6f}")
    print(f"  Sharpe ratio: {np.mean(signal) / np.std(signal) * np.sqrt(252):.4f}")
    
    print(f"\nOrthogonal Signal Statistics (Pure Commodity Alpha):")
    print(f"  Mean return: {np.mean(orthogonal_signal):.6f}")
    print(f"  Sharpe ratio: {np.mean(orthogonal_signal) / np.std(orthogonal_signal) * np.sqrt(252):.4f}")
    
    print(f"\nFactor Loadings (Betas):")
    for i, factor_name in enumerate(["Real Rates", "DXY Strength", "Equity Beta"]):
        print(f"  {factor_name}: {ortho.get_factor_betas()[i]:.4f}")
    
    # Verification
    ortho.verify_orthogonality(["Real Rates", "DXY Strength", "Equity Beta"])
    
    return signal, macro_factors, orthogonal_signal


# ============================================================================
# PRACTICAL EXAMPLE 3: MULTI-FACTOR APPROACH - FAMA-FRENCH STYLE
# ============================================================================

def example_multifactor_removal():
    """
    Remove multiple factor exposures using Fama-French style factors.
    
    Scenario: We have a stock selection signal, and we want to remove
    exposure to market, size, and value factors.
    """
    print("\n" + "="*70)
    print("EXAMPLE 3: MULTI-FACTOR REMOVAL (FAMA-FRENCH STYLE)")
    print("="*70)
    
    np.random.seed(42)
    n_periods = 252
    
    # Fama-French factors
    market_factor = np.random.normal(0.0005, 0.015, n_periods)  # Mkt-RF
    size_factor = np.random.normal(0.0002, 0.008, n_periods)    # SMB
    value_factor = np.random.normal(0.0003, 0.010, n_periods)   # HML
    
    # Stock signal with factor exposures
    # signal = 0.4*market + 0.2*size + 0.3*value + alpha + noise
    alpha = np.random.normal(0.0004, 0.008, n_periods)
    noise = np.random.normal(0, 0.005, n_periods)
    signal = (0.4*market_factor + 0.2*size_factor + 0.3*value_factor + 
              alpha + noise)
    
    # Stack factors
    ff_factors = np.column_stack([market_factor, size_factor, value_factor])
    
    # Try all three orthogonalization methods
    print("\n--- METHOD 1: RESIDUALIZATION ---")
    ortho_residual = ResidualOrthogonalization(signal, ff_factors)
    ortho_residual.fit()
    orthogonal_residual = ortho_residual.get_orthogonal_signal()
    sharpe_residual = (np.mean(orthogonal_residual) / 
                       np.std(orthogonal_residual) * np.sqrt(252))
    print(f"Sharpe ratio: {sharpe_residual:.4f}")
    
    print("\n--- METHOD 2: GRAM-SCHMIDT ---")
    ortho_gs = GramSchmidtOrthogonalization(signal, ff_factors)
    ortho_gs.gram_schmidt()
    orthogonal_gs = ortho_gs.get_orthogonal_signal()
    sharpe_gs = (np.mean(orthogonal_gs) / 
                 np.std(orthogonal_gs) * np.sqrt(252))
    print(f"Sharpe ratio: {sharpe_gs:.4f}")
    
    print("\n--- METHOD 3: PCA ---")
    ortho_pca = PCAOrthogonalization(signal, ff_factors)
    ortho_pca.fit()
    orthogonal_pca = ortho_pca.get_orthogonal_signal()
    sharpe_pca = (np.mean(orthogonal_pca) / 
                  np.std(orthogonal_pca) * np.sqrt(252))
    print(f"Sharpe ratio: {sharpe_pca:.4f}")
    print(f"Variance explained by factors: {ortho_pca.get_variance_explained():.4f}")
    
    # Summary comparison
    print("\n" + "="*70)
    print("COMPARISON SUMMARY")
    print("="*70)
    methods = {
        "Original Signal": np.mean(signal) / np.std(signal) * np.sqrt(252),
        "Residualization": sharpe_residual,
        "Gram-Schmidt": sharpe_gs,
        "PCA": sharpe_pca
    }
    
    for method, sharpe in methods.items():
        print(f"{method:<20}: Sharpe = {sharpe:.4f}")
    
    return ff_factors, signal, orthogonal_residual, orthogonal_gs, orthogonal_pca


# ============================================================================
# VISUALIZATION UTILITIES
# ============================================================================

def plot_orthogonalization_results(original, factors, orthogonal, 
                                   factor_names=None, title="Orthogonalization Results"):
    """
    Create visualization comparing original and orthogonal signals.
    """
    fig, axes = plt.subplots(2, 2, figsize=(14, 10))
    
    # Plot 1: Time series
    ax = axes[0, 0]
    ax.plot(original, label='Original Signal', alpha=0.7)
    ax.plot(orthogonal, label='Orthogonal Signal', alpha=0.7)
    ax.set_title('Signal Comparison Over Time')
    ax.set_xlabel('Period')
    ax.set_ylabel('Returns')
    ax.legend()
    ax.grid(True, alpha=0.3)
    
    # Plot 2: Cumulative returns
    ax = axes[0, 1]
    ax.plot(np.cumprod(1 + original), label='Original Signal', alpha=0.7)
    ax.plot(np.cumprod(1 + orthogonal), label='Orthogonal Signal', alpha=0.7)
    ax.set_title('Cumulative Returns')
    ax.set_xlabel('Period')
    ax.set_ylabel('Cumulative Return')
    ax.legend()
    ax.grid(True, alpha=0.3)
    
    # Plot 3: Correlation with factors
    ax = axes[1, 0]
    if factors.ndim == 1:
        factors = factors.reshape(-1, 1)
    
    if factor_names is None:
        factor_names = [f'Factor {i}' for i in range(factors.shape[1])]
    
    correlations_original = [pearsonr(original, factors[:, i])[0] 
                            for i in range(factors.shape[1])]
    correlations_orthogonal = [pearsonr(orthogonal, factors[:, i])[0] 
                              for i in range(factors.shape[1])]
    
    x = np.arange(len(factor_names))
    width = 0.35
    ax.bar(x - width/2, correlations_original, width, label='Original', alpha=0.7)
    ax.bar(x + width/2, correlations_orthogonal, width, label='Orthogonal', alpha=0.7)
    ax.set_ylabel('Correlation')
    ax.set_title('Correlation with Risk Factors')
    ax.set_xticks(x)
    ax.set_xticklabels(factor_names, rotation=45)
    ax.legend()
    ax.grid(True, alpha=0.3, axis='y')
    ax.axhline(y=0, color='k', linestyle='-', linewidth=0.5)
    
    # Plot 4: Distribution
    ax = axes[1, 1]
    ax.hist(original, bins=30, label='Original', alpha=0.5, density=True)
    ax.hist(orthogonal, bins=30, label='Orthogonal', alpha=0.5, density=True)
    ax.set_title('Return Distribution')
    ax.set_xlabel('Returns')
    ax.set_ylabel('Density')
    ax.legend()
    ax.grid(True, alpha=0.3)
    
    plt.suptitle(title, fontsize=14, fontweight='bold')
    plt.tight_layout()
    return fig


# ============================================================================
# MAIN EXECUTION
# ============================================================================

if __name__ == "__main__":
    print("\n" + "="*70)
    print("ORTHOGONALIZATION IN TRADING - COMPLETE PRACTICAL GUIDE")
    print("="*70)
    
    # Run examples
    signal1, factors1, ortho1 = example_equity_market_neutral()
    
    signal2, factors2, ortho2 = example_commodity_remove_macro()
    
    ff_factors, signal3, ortho3a, ortho3b, ortho3c = example_multifactor_removal()
    
    # Visualization
    print("\n\nGenerating visualizations...")
    fig1 = plot_orthogonalization_results(signal1, factors1, ortho1, 
                                          ["Market Returns"],
                                          "Market Neutrality Example")
    plt.savefig('orthogonal_equity.png', dpi=150, bbox_inches='tight')
    
    fig2 = plot_orthogonalization_results(signal2, factors2, ortho2,
                                          ["Real Rates", "USD Strength", "Equity Beta"],
                                          "Macro Factor Removal Example")
    plt.savefig('orthogonal_commodity.png', dpi=150, bbox_inches='tight')
    
    print("\n" + "="*70)
    print("Analysis complete! Visualizations saved.")
    print("="*70)