import streamlit as st
import numpy as np

st.set_page_config(page_title="Matrix Operations Visualizer", page_icon="🧮", layout="wide")

st.title("🧮 Matrix Operations Visualizer")
st.caption("Built with Streamlit and NumPy. Refer to Streamlit and NumPy docs for details.")

with st.sidebar:
	st.header("Settings")
	st.markdown("Configure matrices and operations.")

st.subheader("Matrix Inputs")

# Controls for matrix sizes
col_size_a, col_size_b = st.columns(2)
with col_size_a:
	st.markdown("**Matrix A size**")
	rows_a = st.number_input("Rows (A)", min_value=1, max_value=8, value=2, step=1, key="rows_a")
	cols_a = st.number_input("Cols (A)", min_value=1, max_value=8, value=2, step=1, key="cols_a")
with col_size_b:
	st.markdown("**Matrix B size**")
	rows_b = st.number_input("Rows (B)", min_value=1, max_value=8, value=2, step=1, key="rows_b")
	cols_b = st.number_input("Cols (B)", min_value=1, max_value=8, value=2, step=1, key="cols_b")

st.markdown("---")

# Helper to build a matrix via grid of number_inputs
@st.cache_data(show_spinner=False)
def _default_matrix_values(rows: int, cols: int, prefix: str) -> list[list[float]]:
	return [[0.0 for _ in range(cols)] for _ in range(rows)]


def render_matrix_input(title: str, rows: int, cols: int, prefix: str) -> np.ndarray:
	st.markdown(f"**{title} values**")
	data_rows: list[list[float]] = []
	for r in range(int(rows)):
		cols_container = st.columns(int(cols), gap="small")
		row_values: list[float] = []
		for c in range(int(cols)):
			with cols_container[c]:
				val = st.number_input(
					label=f"{prefix}[{r+1},{c+1}]",
					min_value=-1e9,
					max_value=1e9,
					value=0.0,
					step=1.0,
					format="%0.3f",
					key=f"{prefix}_{r}_{c}",
				)
			row_values.append(float(val))
		data_rows.append(row_values)
	return np.array(data_rows, dtype=float)

col_a, col_b = st.columns(2)
with col_a:
	A = render_matrix_input("Matrix A", rows_a, cols_a, "A")
with col_b:
	B = render_matrix_input("Matrix B", rows_b, cols_b, "B")

st.divider()

st.subheader("Operations")

st.write("Choose an operation and see the result below.")

operation = st.selectbox(
	"Operation",
	[
		"Add (A + B)",
		"Subtract (A - B)",
		"Element-wise Multiply (A * B)",
		"Matrix Multiply (A @ B)",
		"Scalar Multiply (k * A)",
		"Transpose (A^T)",
		"Determinant det(A)",
		"Inverse inv(A)",
	],
	index=0,
	key="op_select",
)

scalar_k = None
if operation == "Scalar Multiply (k * A)":
	scalar_k = st.number_input("Scalar k", value=2.0, step=1.0, format="%0.3f")

st.divider()

st.subheader("Results")

result = None
error_msg = None

try:
	if operation == "Add (A + B)":
		if A.shape != B.shape:
			error_msg = f"Shape mismatch: A{A.shape} and B{B.shape} must be the same."
		else:
			result = np.add(A, B)
	elif operation == "Subtract (A - B)":
		if A.shape != B.shape:
			error_msg = f"Shape mismatch: A{A.shape} and B{B.shape} must be the same."
		else:
			result = np.subtract(A, B)
	elif operation == "Element-wise Multiply (A * B)":
		if A.shape != B.shape:
			error_msg = f"Shape mismatch: A{A.shape} and B{B.shape} must be the same."
		else:
			result = np.multiply(A, B)
	elif operation == "Matrix Multiply (A @ B)":
		if A.shape[1] != B.shape[0]:
			error_msg = f"Inner dimensions must match: A{A.shape} @ B{B.shape} requires {A.shape[1]} == {B.shape[0]}."
		else:
			result = A @ B
	elif operation == "Scalar Multiply (k * A)":
		result = float(scalar_k) * A
	elif operation == "Transpose (A^T)":
		result = A.T
	elif operation == "Determinant det(A)":
		if A.shape[0] != A.shape[1]:
			error_msg = f"det(A) requires a square matrix, got {A.shape}."
		else:
			result = np.linalg.det(A)
	elif operation == "Inverse inv(A)":
		if A.shape[0] != A.shape[1]:
			error_msg = f"inv(A) requires a square matrix, got {A.shape}."
		else:
			result = np.linalg.inv(A)
except Exception as e:
	error_msg = str(e)

col_left, col_right = st.columns([2, 1])
with col_left:
	st.markdown("**Matrix A**")
	st.dataframe(A)
	st.markdown("**Matrix B**")
	st.dataframe(B)
with col_right:
	if error_msg:
		st.error(error_msg)
	else:
		st.markdown("**Result**")
		if isinstance(result, np.ndarray):
			st.dataframe(result)
		elif result is not None:
			st.write(result)
		else:
			st.write("Select an operation to see results.")
