import React from 'react';
import Select from 'react-select';

// Estilos customizados para deixar o select com a cara do nosso app
const customStyles = {
  control: (provided) => ({
    ...provided,
    backgroundColor: 'var(--cor-fundo-secundario)',
    borderColor: 'var(--cor-borda)',
    color: 'var(--cor-texto-principal)',
    boxShadow: 'none',
    '&:hover': {
      borderColor: 'var(--cor-primaria)'
    }
  }),
  menu: (provided) => ({
    ...provided,
    backgroundColor: '#a4b2cafa',
    color: '#fff',
    border: '1px solid var(--cor-borda)',

  }),
  option: (provided, state) => ({
    ...provided,
    backgroundColor: state.isSelected ? 'var(--cor-primaria)' : state.isFocused ? 'rgba(74, 222, 128, 0.2)' : 'var(--cor-fundo-secundario)',
    color: 'var(--cor-texto-principal)',
    zIndex: 100
  }),
  multiValue: (provided) => ({
    ...provided,
    backgroundColor: 'rgba(74, 222, 128, 0.3)',
  }),
  multiValueLabel: (provided) => ({
    ...provided,
    color: '#c8e6c9',
  }),
  multiValueRemove: (provided) => ({
    ...provided,
    color: '#c8e6c9',
    ':hover': {
      backgroundColor: 'var(--cor-primaria)',
      color: 'white',
    },
  }),
  input: (provided) => ({
    ...provided,
    color: 'var(--cor-texto-principal)',
  }),
};


function MultiSelectComponent({ options, value, onChange }) {
  // Converte nossas categorias para o formato que a biblioteca react-select espera ({ value, label })
  const selectOptions = options.map(opt => ({ value: opt.id, label: opt.name }));

  // Converte o valor selecionado (que vem do nosso estado) para o mesmo formato
  const selectedValue = value.map(val => ({ value: val.id, label: val.name }));

  // Quando o usuário muda a seleção, convertemos de volta para o nosso formato antes de chamar o onChange
  const handleChange = (selectedOptions) => {
    const selectedIds = selectedOptions.map(opt => opt.value.toString());
    onChange(selectedIds);
  };

  return (
    <Select
      isMulti
      options={selectOptions}
      value={selectedValue}
      onChange={handleChange}
      styles={customStyles}
      placeholder="Selecione as categorias..."
      noOptionsMessage={() => "Nenhuma categoria encontrada"}
    />
  );
}

export default MultiSelectComponent;