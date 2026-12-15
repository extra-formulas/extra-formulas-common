# extra-formulas common code
Common code for SaltStack extra-formulas

## load_config.jinja
This Jinja script loads and merges/flattens values from different sources. It's a generalized version of the `map.jinja` script used in SaltStack formulas. Because of the technology involved, there are no "parameters" to "pass" to the script. Instead the "context" is passed. You need to declare the "parameters" and then "call/import" the script. It expects your default files to live in a `defaults` directory in the root module, for cases with submodules, otherwise simply "the module".

The declaration is a simple variable called `default_sources`. It should be a dictionary containing certain values:
### module
 Can be a string or a list of strings (a string is converted to a list with a single element). It's the "path" of the module to load values for. This is how submodules are supported.
### defaults
 It's a boolean flag to request loading the values from the `defaults.yaml` file. These values will apply in ALL cases, including submodules. These usually include settings that MUST be present for the formula to work, and are the software global defaults or a "safe" assumption/guess.
### pillar
 It's a boolean flag to request loading the values from the pillar. It's merged AS IS; no lookup pattern, the base pillar is loaded into the resulting object.
### grains
 This is a list of all the grains that will be used to add values to the result; the files/values will be loaded and applied in the same order that they appear in the list. Each file should be exactly the name of the grain with the `.yaml` suffix.

### Basic example

Directory structure:
```
- spam
  - defaults
    - defaults.yaml
    - os.yaml
    - os_family.yaml
    - osfinger.yaml
  - init.sls
```

The `init.sls` file should start with something like this:
```
{%- set default_sources = {'module' : 'spam', 'defaults' : True, 'pillar' : True, 'grains' : ['os_family', 'os', 'osfinger']} %}
{%- from "extra_formulas_common/load_config.jinja" import config as spam with context %}

{%- if spam.use is defined %}
...
```

### Submodule example

Directory structure:
```
- foo
  - bar
    - init.sls
  - defaults
    - defaults.yaml
    - os.yaml
    - os_family.yaml
    - osfinger.yaml
  - init.sls
```

The `bar/init.sls` file should start with something like this:
```
{%- set default_sources = {'module' : ['foo', 'bar'], 'defaults' : True, 'pillar' : True, 'grains' : ['os_family', 'os', 'osfinger']} %}
{%- from "extra_formulas_common/load_config.jinja" import config as bar with context %}

{%- if bar.use is defined %}
...
```

## gpg_ execution module

Extended gpg execution module. This module implements extra execution actions related to the gpg module.

## rpm_ execution module

This module implements extra functionality related to the rpm module.