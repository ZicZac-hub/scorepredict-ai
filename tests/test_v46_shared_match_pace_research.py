import numpy as np
import pytest
from v46_shared_match_pace_research import distributions, compare, SHAPE

def test_shared_gamma_preserves_means_and_marginals_but_adds_covariance():
    arms=distributions(1.5,1.2)
    independent=arms["independent_gamma"]
    shared=arms["shared_gamma"]
    h,a=np.indices(shared.shape)
    assert shared.sum()==pytest.approx(1)
    assert np.allclose(shared.sum(axis=0),independent.sum(axis=0),atol=1e-9)
    assert np.allclose(shared.sum(axis=1),independent.sum(axis=1),atol=1e-9)
    assert float((shared*h*a).sum())-1.5*1.2==pytest.approx(1.5*1.2/SHAPE,abs=1e-7)
    assert float((shared*h).sum())==pytest.approx(1.5)
    assert float((shared*a).sum())==pytest.approx(1.2)

def test_proper_scores_keep_out_of_grid_actuals():
    grid=np.zeros((5,5))
    grid[:2,:2]=[[.2,.3],[.3,.2]]
    rows=compare(grid,(5,4))
    assert rows["archived_control"]["top_score_hit"] is False
    assert rows["archived_control"]["exact_log_loss"]>30
    assert rows["shared_gamma"]["exact_log_loss"]>0

def test_invalid_rate_rejected():
    with pytest.raises(ValueError):
        distributions(0,1)
